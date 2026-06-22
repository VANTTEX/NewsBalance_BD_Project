import feedparser
import pandas as pd
from datetime import datetime
import json
import hashlib

RSS_FEEDS = {
    'lenta.ru': 'https://lenta.ru/rss',
    'rbc.ru': 'https://www.rbc.ru/v20/rubric/rss',
    'ria.ru': 'https://ria.ru/export/rss2/index.xml',
    'tass.ru': 'https://tass.ru/rss/v2.xml',
    'gazeta.ru': 'https://www.gazeta.ru/export/rss/line.xml',
    'kommersant.ru': 'https://www.kommersant.ru/RSS/news.xml',
    'fontanka.ru': 'https://www.fontanka.ru/rss/main.xml',
    'nv.ru': 'https://www.nv.ru/rss/news.xml',
    'rt.com': 'https://rt.com/rss/news/',
    'bbc.com': 'https://feeds.bbci.co.uk/news/world/rss.xml',
}

TRUST_MAP = {
    'lenta.ru': 0.75,
    'rbc.ru': 0.80,
    'ria.ru': 0.70,
    'tass.ru': 0.80,
    'gazeta.ru': 0.70,
    'kommersant.ru': 0.85,
    'fontanka.ru': 0.65,
    'nv.ru': 0.60,
    'rt.com': 0.55,
    'bbc.com': 0.85,
}

CATEGORY_KEYWORDS = {
    'Политика': ['президент', 'премьер', 'министр', 'дума', 'закон', 'санкц',
                 'выбор', 'партия', 'власть', 'политик', 'депутат', 'губернатор'],
    'Экономика': ['экономик', 'рынок', 'цена', 'акци', 'валют', 'бюджет',
                  'налог', 'ввп', 'бизнес', 'банк', 'кредит', 'инвест', 'млрд'],
    'Наука': ['учен', 'исследов', 'открыт', 'наук', 'вакцин', 'генн',
              'космос', 'ракет', 'климат', 'физик', 'биолог', 'археолог'],
    'Спорт': ['спорт', 'матч', 'чемпион', 'олимпи', 'футбол', 'хоккей',
              'теннис', 'клуб', 'лига', 'турнир', 'медал'],
    'Криминал': ['убий', 'задержал', 'арестов', 'суд', 'полиц', 'преступлен',
                 'кража', 'ограблен', 'наркотик', 'фсб', 'мвд', 'приговор'],
    'Происшествия': ['авари', 'катастроф', 'пожар', 'наводнен', 'землетрясен',
                     'столкнов', 'самолет', 'пассажир', 'турбулент'],
    'Культура': ['кино', 'фильм', 'сериал', 'музык', 'театр', 'книг',
                 'актер', 'режиссер', 'премь', 'фестивал', 'музе'],
    'Здоровье': ['здоров', 'врач', 'больниц', 'лечени', 'болезн', 'вирус',
                 'рак', 'вакцин', 'ковид', 'минздрав', 'хирург'],
    'Технологии': ['технолог', 'компьютер', 'интернет', 'приложен', 'стартап',
                   'робот', 'искусственн', 'кибер', 'данных', 'цифров'],
}


def classify_title(title):
    title_lower = str(title).lower()
    scores = {}
    for cat, words in CATEGORY_KEYWORDS.items():
        s = sum(1 for w in words if w in title_lower)
        if s > 0:
            scores[cat] = s
    return max(scores, key=scores.get) if scores else 'Другое'


def make_id(title):
    return hashlib.md5(title.encode('utf-8')).hexdigest()[:16]


def parse_feeds(max_per_feed=10):
    all_articles = []

    for source, url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:max_per_feed]:
                title = entry.get('title', '').strip()
                if not title:
                    continue

                summary = entry.get('summary', entry.get('description', ''))
                published = entry.get('published', entry.get('updated', ''))

                try:
                    pub_dt = datetime(*entry.published_parsed[:6]) if entry.get('published_parsed') else None
                except Exception:
                    pub_dt = None

                article = {
                    'id': make_id(title),
                    'title': title,
                    'text': summary[:500] if summary else '',
                    'source': source,
                    'category': classify_title(title),
                    'published': pub_dt.isoformat() if pub_dt else published,
                    'published_ts': pub_dt,
                    'trust': TRUST_MAP.get(source, 0.65),
                    'relevance': 0.5,
                }
                all_articles.append(article)
        except Exception as e:
            print(f'Error parsing {source}: {e}')

    return all_articles


def parse_to_dataframe(**kwargs):
    articles = parse_feeds(**kwargs)
    if not articles:
        return pd.DataFrame()
    df = pd.DataFrame(articles)
    return df


if __name__ == '__main__':
    df = parse_to_dataframe()
    print(f'Parsed {len(df)} articles')
    print(df['source'].value_counts().to_string())
    print()
    print(df[['title', 'category', 'source']].head(10).to_string())
    df.to_csv('live_news.csv', index=False)
    print('\nSaved to live_news.csv')
