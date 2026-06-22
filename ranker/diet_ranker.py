from datetime import datetime
import pandas as pd
import math

MODE_DESCRIPTIONS = {
    'top': 'Лучшие статьи по совокупной оценке (доверие + релевантность + свежесть)',
    'chronology': 'Самые свежие новости, без оценки качества',
    'balance': 'Каждая тема представлена поровну — нет доминирования политики',
    'trusted': 'Только проверенные источники (Trust ≥ 70%)',
}


def compute_freshness(published_ts, now=None):
    now = now or datetime.utcnow()
    if published_ts is None:
        return 0.5
    try:
        delta = (now - published_ts).total_seconds()
    except TypeError:
        return 0.5
    return max(0.0, 1.0 - min(delta / (60 * 60 * 24 * 30), 1.0))


def compute_score(article):
    trust = float(article.get('trust', 0.5))
    fresh = compute_freshness(article.get('published_ts'))
    return trust * 0.6 + fresh * 0.4

score = compute_score


def filter_and_rank(df, mode='top', top_n=50):
    if mode == 'top':
        return _rank_top(df, top_n)
    elif mode == 'chronology':
        return _rank_chronology(df, top_n)
    elif mode == 'balance':
        return _rank_balance(df, top_n)
    elif mode == 'trusted':
        return _rank_trusted(df, top_n)
    else:
        return _rank_top(df, top_n)


def _rank_top(df, top_n):
    result = df.copy()
    result['score'] = result.apply(lambda r: compute_score(r.to_dict()), axis=1)
    return result.sort_values('score', ascending=False).head(top_n)


def _rank_chronology(df, top_n):
    result = df.copy()
    result['_pub_sort'] = pd.to_datetime(result['published'], errors='coerce')
    result = result.sort_values('_pub_sort', ascending=False, na_position='last')
    result = result.drop(columns=['_pub_sort'])
    return result.head(top_n)


def _rank_balance(df, top_n):
    categories = df['category'].unique()
    n_cats = len(categories)
    if n_cats == 0:
        return df.head(top_n)

    per_cat = max(1, top_n // n_cats)
    remainder = top_n - per_cat * n_cats

    result = []
    cat_counts = df['category'].value_counts().to_dict()

    for cat in sorted(categories):
        cat_df = df[df['category'] == cat].copy()
        cat_df['score'] = cat_df.apply(lambda r: compute_score(r.to_dict()), axis=1)
        cat_df = cat_df.sort_values('score', ascending=False)
        take = per_cat + (1 if remainder > 0 else 0)
        remainder -= 1
        result.append(cat_df.head(min(take, len(cat_df))))

    if not result:
        return df.head(top_n)

    return pd.concat(result).sort_values('category').head(top_n)


def _rank_trusted(df, top_n):
    result = df[df['trust'] >= 0.70].copy()
    result['score'] = result.apply(lambda r: compute_score(r.to_dict()), axis=1)
    return result.sort_values('score', ascending=False).head(top_n)
