import re
import hashlib
from pathlib import Path
from datetime import datetime

import pandas as pd

IN = Path('news.csv')
OUT = Path('russian_news_clean.csv')

TRUST_MAP = {
    'ria.ru': 0.8,
    'lenta.ru': 0.7
}

CATEGORY_RULES = [
    ('Политика', ['полит', 'власть', 'правител']),
    ('Экономика', ['эконом', 'бирж', 'рынок', 'бизнес']),
    ('Спорт', ['спорт', 'футбол', 'хоккей', 'гонка']),
    ('Наука', ['наука', 'исслед', 'исследов']),
    ('Культура', ['культур', 'театр', 'кино', 'музык'])
]

HTML_RE = re.compile(r'<[^>]+>')
MULTISPACE_RE = re.compile(r"\s+")


def fix_mojibake(s: str) -> str:
    if not isinstance(s, str):
        return s
    # common fix: bytes interpreted as latin1 -> decode as utf-8
    try:
        fixed = s.encode('latin1').decode('utf-8')
        # heuristics: if fixed contains Cyrillic and original did not, accept
        if re.search('[\u0400-\u04FF]', fixed) and not re.search('[\u0400-\u04FF]', s):
            return fixed
    except Exception:
        pass
    return s


def clean_text(s: str) -> str:
    if pd.isna(s):
        return ''
    s = str(s)
    s = fix_mojibake(s)
    s = HTML_RE.sub(' ', s)
    s = MULTISPACE_RE.sub(' ', s)
    return s.strip()


def infer_category(row) -> str:
    candidates = []
    for col in ('rubric', 'subrubric', 'tags'):
        val = row.get(col, '')
        if pd.isna(val):
            continue
        val = str(val).lower()
        candidates.append(val)
    txt = ' '.join(candidates)
    for cat, keywords in CATEGORY_RULES:
        for kw in keywords:
            if kw in txt:
                return cat
    return 'Other'


def compute_trust(source: str) -> float:
    if not isinstance(source, str):
        return 0.6
    s = source.lower().strip()
    return TRUST_MAP.get(s, 0.6)


def make_id(row) -> str:
    key = (str(row.get('source','')) + '|' + str(row.get('title','')) + '|' + str(row.get('publication_date','')))
    return hashlib.sha1(key.encode('utf-8')).hexdigest()[:16]


def main():
    if not IN.exists():
        print('Input file not found:', IN)
        return
    print('Reading', IN)
    # try utf-8 then cp1251 fallback
    try:
        df = pd.read_csv(IN, dtype=str)
    except Exception:
        df = pd.read_csv(IN, encoding='cp1251', dtype=str)

    n0 = len(df)
    print('Rows read:', n0)

    # clean columns
    for col in ['title', 'text', 'rubric', 'subrubric', 'tags', 'source']:
        if col in df.columns:
            df[col] = df[col].apply(clean_text)
        else:
            df[col] = ''

    # infer category
    df['category'] = df.apply(lambda r: infer_category(r), axis=1)

    # parse publication_date
    if 'publication_date' in df.columns:
        df['published_ts'] = pd.to_datetime(df['publication_date'], errors='coerce')
    else:
        df['published_ts'] = pd.NaT

    # shift timestamps so newest ~ now while preserving relative order
    published = pd.to_datetime(df['published_ts'], errors='coerce')
    now = pd.Timestamp.utcnow()
    if published.notna().any():
        max_ts = published.max()
        if pd.isna(max_ts):
            df['published'] = now.isoformat()
        else:
            # compute delta using numpy datetime64 to avoid tz-aware/naive issues
            delta = pd.to_timedelta(now.to_datetime64() - max_ts.to_datetime64())
            df['published'] = (published + delta).dt.tz_localize(None).dt.strftime('%Y-%m-%dT%H:%M:%S')
    else:
        df['published'] = now.isoformat()

    # trust
    df['trust'] = df['source'].apply(compute_trust)

    # id
    df['id'] = df.apply(make_id, axis=1)

    # final text cleaning (shorten long text)
    df['text'] = df['text'].fillna('').str.replace('\n', ' ').str.strip()

    out_cols = ['id','title','text','source','category','published','trust']
    out_df = df[out_cols]
    out_df.to_csv(OUT, index=False, encoding='utf-8')
    print('Wrote cleaned file:', OUT, 'Rows:', len(out_df))
    print('Sample:')
    print(out_df.head(5).to_string(index=False, max_colwidth=80))


if __name__ == '__main__':
    main()
