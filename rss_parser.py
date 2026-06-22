import feedparser
import pandas as pd
from datetime import datetime
import hashlib
import re as _re

RSS_FEEDS = {
    'lenta.ru': 'https://lenta.ru/rss',
    'rbc.ru': 'https://www.rbc.ru/v20/rubric/rss',
    'ria.ru': 'https://ria.ru/export/rss2/index.xml',
    'tass.ru': 'https://tass.ru/rss/v2.xml',
    'gazeta.ru': 'https://www.gazeta.ru/export/rss/line.xml',
    'kommersant.ru': 'https://www.kommersant.ru/RSS/news.xml',
    'fontanka.ru': 'https://www.fontanka.ru/rss/main.xml',
    'iz.ru': 'https://iz.ru/rss',
    'kp.ru': 'https://www.kp.ru/rss/all.xml',
    'ura.news': 'https://ura.news/rss',
    'zona.media': 'https://zona.media/rss',
    'meduza.io': 'https://meduza.io/rss/all',
    'echo.msk.ru': 'https://echo.msk.ru/rss/news.xml',
    'novayagazeta.ru': 'https://novayagazeta.ru/rss',
    'theins.ru': 'https://theins.ru/feed',
    'nv.ru': 'https://www.nv.ru/rss/news.xml',
    'grani.ru': 'https://grani.ru/rss',
    'gazeta.ru/sports': 'https://www.gazeta.ru/export/rss/sport.xml',
    'gazeta.ru/culture': 'https://www.gazeta.ru/export/rss/culture.xml',
    'gazeta.ru/tech': 'https://www.gazeta.ru/export/rss/tech.xml',
    'gazeta.ru/auto': 'https://www.gazeta.ru/export/rss/auto.xml',
    'gazeta.ru/lifestyle': 'https://www.gazeta.ru/export/rss/lifestyle.xml',
    'kommersant.ru/rubric': 'https://www.kommersant.ru/RSS/7.xml',
    'kommersant.ru/rubric2': 'https://www.kommersant.ru/RSS/3.xml',
    'kommersant.ru/rubric3': 'https://www.kommersant.ru/RSS/1.xml',
    'kommersant.ru/rubric4': 'https://www.kommersant.ru/RSS/5.xml',
    'kommersant.ru/rubric5': 'https://www.kommersant.ru/RSS/9.xml',
    'iz.ru/theme': 'https://iz.ru/rss/themes/all.xml',
    'iz.ru/rubric': 'https://iz.ru/rss/rubric/2',
    'iz.ru/rubric2': 'https://iz.ru/rss/rubric/10',
    'iz.ru/rubric3': 'https://iz.ru/rss/rubric/18',
    'ria.ru/society': 'https://ria.ru/export/rss2/society/index.xml',
    'ria.ru/economy': 'https://ria.ru/export/rss2/economy/index.xml',
    'ria.ru/politics': 'https://ria.ru/export/rss2/politics/index.xml',
    'ria.ru/science': 'https://ria.ru/export/rss2/science/index.xml',
    'ria.ru/culture': 'https://ria.ru/export/rss2/culture/index.xml',
    'ria.ru/sport': 'https://ria.ru/export/rss2/sport/index.xml',
    'ria.ru/defense': 'https://ria.ru/export/rss2/defense/index.xml',
    'rbc.ru/v20/rubric/society': 'https://www.rbc.ru/v20/rubric/society/rss',
    'rbc.ru/v20/rubric/politics': 'https://www.rbc.ru/v20/rubric/politics/rss',
    'rbc.ru/v20/rubric/technology': 'https://www.rbc.ru/v20/rubric/technology/rss',
    'rbc.ru/v20/rubric/finance': 'https://www.rbc.ru/v20/rubric/finance/rss',
    'tass.ru/politics': 'https://tass.ru/rss/v2/politics.xml',
    'tass.ru/society': 'https://tass.ru/rss/v2/society.xml',
    'tass.ru/economy': 'https://tass.ru/rss/v2/economy.xml',
    'tass.ru/science': 'https://tass.ru/rss/v2/science.xml',
    'tass.ru/army': 'https://tass.ru/rss/v2/army.xml',
    'tass.ru/culture': 'https://tass.ru/rss/v2/culture.xml',
    'tass.ru/sport': 'https://tass.ru/rss/v2/sport.xml',
    'kp.ru/auto': 'https://www.kp.ru/rss/all/auto.xml',
    'kp.ru/realty': 'https://www.kp.ru/rss/all/realty.xml',
    'fontanka.ru/sport': 'https://www.fontanka.ru/rss/sport.xml',
    'fontanka.ru/auto': 'https://www.fontanka.ru/rss/auto.xml',
    'smartnews.ru': 'https://smartnews.ru/rss/all',
    'rosbalt.ru': 'https://www.rosbalt.ru/rss.xml',
    'regnum.ru': 'https://regnum.ru/rss',
    'inopressa.ru': 'https://www.inopressa.ru/rss',
    'inosmi.ru': 'https://inosmi.ru/rss',
    'russian.rt.com': 'https://russian.rt.com/rss',
    'topru.org': 'https://topru.org/rss',
    'versia.ru': 'https://versia.ru/rss',
    'vesti.ru': 'https://www.vesti.ru/rss',
    'lenta.ru/rubrics': 'https://lenta.ru/rubrics/economics/rss',
    'ng.ru': 'https://www.ng.ru/rss/',
    'pravda.ru': 'https://www.pravda.ru/rss.xml',
    'gazeta.spb.ru': 'https://www.gazeta.spb.ru/rss/all.xml',
    'mk.ru': 'https://www.mk.ru/rss',
    'lenta.ru/rubrics/russia': 'https://lenta.ru/rubrics/russia/rss',
    'lenta.ru/rubrics/world': 'https://lenta.ru/rubrics/world/rss',
    'lenta.ru/rubrics/culture': 'https://lenta.ru/rubrics/culture/rss',
    'lenta.ru/rubrics/science': 'https://lenta.ru/rubrics/science/rss',
    'lenta.ru/rubrics/tech': 'https://lenta.ru/rubrics/cyberspace/rss',
    'lenta.ru/rubrics/sport': 'https://lenta.ru/rubrics/sport/rss',
}

TRUST_MAP = {
    'lenta.ru': 0.75, 'rbc.ru': 0.80, 'ria.ru': 0.70, 'tass.ru': 0.80,
    'gazeta.ru': 0.70, 'kommersant.ru': 0.85, 'fontanka.ru': 0.65,
    'iz.ru': 0.65, 'kp.ru': 0.60, 'ura.news': 0.65,
    'zona.media': 0.70, 'meduza.io': 0.80, 'echo.msk.ru': 0.75,
    'novayagazeta.ru': 0.80, 'theins.ru': 0.75, 'nv.ru': 0.60,
    'grani.ru': 0.70,
    'gazeta.ru/sports': 0.70, 'gazeta.ru/culture': 0.70, 'gazeta.ru/tech': 0.70,
    'gazeta.ru/auto': 0.70, 'gazeta.ru/lifestyle': 0.70,
    'kommersant.ru/rubric': 0.85, 'kommersant.ru/rubric2': 0.85,
    'kommersant.ru/rubric3': 0.85, 'kommersant.ru/rubric4': 0.85,
    'kommersant.ru/rubric5': 0.85,
    'iz.ru/theme': 0.65, 'iz.ru/rubric': 0.65, 'iz.ru/rubric2': 0.65,
    'iz.ru/rubric3': 0.65,
    'ria.ru/society': 0.70, 'ria.ru/economy': 0.70, 'ria.ru/politics': 0.70,
    'ria.ru/science': 0.70, 'ria.ru/culture': 0.70, 'ria.ru/sport': 0.70,
    'ria.ru/defense': 0.70,
    'rbc.ru/v20/rubric/society': 0.80, 'rbc.ru/v20/rubric/politics': 0.80,
    'rbc.ru/v20/rubric/technology': 0.80, 'rbc.ru/v20/rubric/finance': 0.80,
    'tass.ru/politics': 0.80, 'tass.ru/society': 0.80, 'tass.ru/economy': 0.80,
    'tass.ru/science': 0.80, 'tass.ru/army': 0.80, 'tass.ru/culture': 0.80,
    'tass.ru/sport': 0.80,
    'kp.ru/auto': 0.60, 'kp.ru/realty': 0.60,
    'fontanka.ru/sport': 0.65, 'fontanka.ru/auto': 0.65,
    'smartnews.ru': 0.55, 'rosbalt.ru': 0.65, 'regnum.ru': 0.60,
    'inopressa.ru': 0.70, 'inosmi.ru': 0.70,
    'russian.rt.com': 0.55, 'topru.org': 0.50, 'versia.ru': 0.55,
    'vesti.ru': 0.65, 'lenta.ru/rubrics': 0.75, 'ng.ru': 0.65,
    'pravda.ru': 0.55, 'gazeta.spb.ru': 0.65, 'mk.ru': 0.60,
    'lenta.ru/rubrics/russia': 0.75, 'lenta.ru/rubrics/world': 0.75,
    'lenta.ru/rubrics/culture': 0.75, 'lenta.ru/rubrics/science': 0.75,
    'lenta.ru/rubrics/tech': 0.75, 'lenta.ru/rubrics/sport': 0.75,
}

TRUST_MAP = {
    'lenta.ru': 0.75, 'rbc.ru': 0.80, 'ria.ru': 0.70, 'tass.ru': 0.80,
    'gazeta.ru': 0.70, 'kommersant.ru': 0.85, 'fontanka.ru': 0.65,
    'nv.ru': 0.60, 'rt.com': 0.55, 'bbc.com': 0.85,
    'iz.ru': 0.65, 'kp.ru': 0.60, 'ura.news': 0.65,
    'zona.media': 0.70, 'meduza.io': 0.80, 'echo.msk.ru': 0.75,
    'grani.ru': 0.70, 'novayagazeta.ru': 0.80,     'theins.ru': 0.75,
    'reuters.com': 0.90, 'apnews.com': 0.90, 'theguardian.com': 0.85,
    'dw.com': 0.80, 'aljazeera.com': 0.75, 'nytimes.com': 0.85,
    'washingtonpost.com': 0.80, 'cnn.com': 0.75, 'foxnews.com': 0.55,
    'bloomberg.com': 0.85, 'ft.com': 0.85, 'wsj.com': 0.85,
}

CATEGORY_KEYWORDS = {
    'Политика': [
        'президент', 'премьер', 'министр', 'дума', 'закон', 'санкц', 'выбор',
        'партия', 'власть', 'политик', 'депутат', 'губернатор', 'кремл',
        'лукшенко', 'навальн', 'трамп', 'зеленск', 'порошенко', 'олигарх',
        'конституц', 'референдум', 'канцлер', 'госсекретар', 'посол',
        'дипломат', 'МИД', 'госдум', 'совет федер', 'администрац',
        'оппозици', 'протест', 'демонстрац', 'митинг', 'отставк', 'импичмент',
        'голосован', 'договор', 'соглашен', 'переговор', 'саммит',
        'НАТО', 'ООН', 'ЕС ', 'евросоюз', 'госдеп', 'Белый дом',
        'заявил', 'заявила', 'заявили', 'сообщил', 'сообщила', 'объявил',
        'putin', 'trump', 'zelensky', 'zelensk', 'biden', 'macron', 'merkel',
        'starmer', 'meloni', 'netanyahu', 'erdogan', 'xi ', 'moon',
        'white house', 'kremlin', 'congress', 'senate', 'parliament',
        'election', 'vote', 'sanction', 'diplomat', 'minister', 'chancellor',
        'president', 'government', 'political', 'party', 'opposition',
        'protest', 'coup', 'resign', 'impeach', 'treaty', 'summit',
        'nato', 'un ', 'eu ', 'united nations', 'european union',
        'cabinet', 'legislation', 'policy', 'ambassador',
    ],
    'Война и конфликты': [
        'войн', 'конфликт', 'удар', 'обстрел', 'бомб', 'ракет',
        'ВСУ', 'БПЛА', 'дрон', 'миноборо', 'армия', 'военн', 'генерал',
        'фронт', 'позиц', 'наступлен', 'контрнаступ', 'оборон',
        'эвакуац', 'мино', 'насил', 'жертв', 'погиб', 'убит',
        'освобожд', 'оккуп', 'аннекс', 'Крым', 'Донецк', 'Луганск',
        'Харьков', 'Запорож', 'Херсон', 'Мариупол', 'Севастопол',
        'Константиновк', 'Мелитопол', 'Бахмут', 'Авдеевк',
        'Израиль', 'ЦАХАЛ', 'Хамас', 'Ливан', 'Сирия', 'Газа',
        'Палестин', 'иран', 'ирак', 'йемен', 'хусит',
        'terrorism', 'terrorist', 'attack', 'bombing', 'missile',
        'drone', 'military', 'army', 'troops', 'combat', 'strike',
        'war', 'conflict', 'invasion', 'occupation', 'ceasefire',
        'ukraine', 'donbas', 'crimea', 'kharkiv', 'kyiv', 'zelensky',
        'israel', 'gaza', 'hamas', 'hezbollah', 'lebanon', 'iran',
        'pentagon', 'nato', 'frontline', 'casualt', 'wounded', 'killed',
    ],
    'Экономика': [
        'экономик', 'рынок', 'цена', 'акци', 'валют', 'доллар', 'рубль',
        'бюджет', 'налог', 'инфляц', 'ввп', 'бизнес', 'банк', 'кредит',
        'ипотек', 'зарплат', 'доход', 'расход', 'финанс', 'инвест',
        'торговл', 'экспорт', 'импорт', 'компани', 'бирж', 'нефт',
        'аренд', 'квартир', 'стоимость', 'миллиард', 'миллион', 'млрд', 'млн',
        'тендер', 'госзакуп', 'актив', 'дивиденд', 'прибыл', 'убытк',
        'курс', 'ставк', 'рефинансиров', 'центробанк', 'министр financ',
        'SOCAR', 'газпром', 'роснефт', 'лотос', 'shell', 'bp ',
        'gas', 'oil', 'crude', 'opec', 'revenue', 'gdp', 'inflation',
        'market', 'stock', 'trade', 'export', 'import', 'tariff',
        'economy', 'economic', 'finance', 'bank', 'credit', 'debt',
        'currency', 'dollar', 'euro', 'rub', 'budget', 'tax',
    ],
    'Происшествия': [
        'авари', 'катастроф', 'пожар', 'наводнен', 'землетрясен',
        'столкнов', 'пассажир', 'турбулен', 'авария', 'крушени',
        'промышлен', 'взрыв', 'обруш', 'затопи', 'провали', 'горит',
        'расследован', 'инцидент', 'ЧП', 'трагеди', 'нештатн',
        'accident', 'crash', 'fire', 'disaster', 'explosion', 'collapse',
        'flood', 'earthquake', 'emergency', 'incident', 'tragedy',
        'derail', 'derailment', 'collision', 'derail',
    ],
    'Криминал': [
        'убий', 'убил', 'задержал', 'арестов', 'суд ', 'прокурор',
        'полиц', 'уголовн', 'преступлен', 'кража', 'ограблен', 'похити',
        'насилов', 'покушен', 'наркотик', 'оружие', 'поджог', 'мошенничеств',
        'взятк', 'шантаж', 'угон', 'избил', 'изнасилов', 'осужд',
        'приговор', 'следств', 'фсб', 'мвд', 'прокурату', 'стрельб',
        'нападен', 'надругал', 'пристрел', 'выстрелил', 'застрелил',
        'criminal', 'murder', 'kill', 'arrest', 'police', 'shoot',
        'robbery', 'theft', 'drug', 'weapon', 'trial', 'court',
        'suspect', 'crime', 'fraud', 'attack', 'shooting', 'stab',
        'violence', 'assault', 'prison', 'jail', 'sentence',
    ],
    'Наука и технологии': [
        'учен', 'исследов', 'открыт', 'наук', 'вакцин', 'генн', 'космос',
        'ракет', 'климат', 'физик', 'биолог', 'археолог', 'технолог',
        'компьютер', 'интернет', 'приложен', 'стартап', 'робот',
        'искусственн', 'кибер', 'цифров', 'квантов', 'лаборатор',
        'исследовател', 'астрофиз', 'телескоп', 'спутник', 'НАСА',
        'scientist', 'research', 'discovery', 'study', 'technology',
        'ai ', 'artificial intelligence', 'robot', 'space', 'nasa',
        'computer', 'software', 'internet', 'digital', 'cyber',
        'vaccine', 'genome', 'climate', 'physics', 'biology',
    ],
    'Спорт': [
        'спорт', 'матч', 'чемпион', 'олимпи', 'футбол', 'хоккей',
        'теннис', 'баскетбол', 'бокс', 'клуб', 'лига', 'турнир',
        'соревнован', 'рекорд', 'медал', 'тренер', 'сборн', 'гран-при',
        'лыж', 'плаван', 'фигурист', 'лыжник', 'бег', 'марафон',
        'спортсмен', 'олимпиад', 'первенств', 'кубок', 'финал',
        'athlete', 'sport', 'football', 'soccer', 'tennis', 'nba',
        'nfl', 'mlb', 'championship', 'tournament', 'olympics', 'goal',
        'match', 'team', 'league', 'player', 'coach', 'race', 'medal',
    ],
    'Культура и общество': [
        'кино', 'фильм', 'сериал', 'музык', 'песн', 'альбом', 'театр',
        'опера', 'худож', 'книг', 'литерату', 'поэт', 'актер', 'актрис',
        'режиссер', 'премь', 'оскар', 'грэмми', 'фестивал', 'выставк',
        'музе', 'галере', 'звезд', 'певец', 'певиц', 'умер', 'скончал',
        'похорон', 'памят', 'юбилей', 'рождени', 'свадьб',
        'actress', 'actor', 'movie', 'film', 'music', 'album', 'concert',
        'theater', 'theatre', 'book', 'author', 'artist', 'gallery',
        'museum', 'award', 'oscar', 'grammy', 'celebrity', 'died',
        'death', 'funeral', 'wedding', 'birthday', 'anniversary',
    ],
    'Здоровье': [
        'здоров', 'врач', 'больниц', 'лечени', 'болезн', 'вирус',
        'инфекц', 'рак', 'диагноз', 'симптом', 'пандеми', 'ковид',
        'минздрав', 'эпидеми', 'хирург', 'медикамент', 'аптек',
        'операц', 'больниц', 'пациент', 'таблетк', 'вакцин',
        'hospital', 'doctor', 'health', 'disease', 'virus', 'cancer',
        'patient', 'treatment', 'medical', 'surgery', 'epidemic',
        'pandemic', 'covid', 'medicine', 'clinic', 'nurse',
    ],
    'Происшествия (ДТП и катастрофы)': [
        'дтп', 'пострадал', 'пострадавш', 'жертв', 'погиб', 'погибл',
        'утонул', 'тонул', 'отрав', 'сгорел', 'горел',
        'vertolet', 'вертолет', 'пропал', 'пропавш', 'поиск',
        'автобус', 'поезд', 'самолет', 'аэропорт', 'рейс',
        'ограничен', 'задерж', 'отмен',
        'wounded', 'injured', 'victims', 'died', 'killed',
        'helicopter', 'plane', 'airport', 'train', 'bus',
        'rescue', 'missing', 'search',
    ],
}


def strip_html(text):
    return _re.sub(r'<[^>]+>', '', str(text)).strip()

def classify_title(title):
    title_lower = str(title).lower()
    scores = {}
    for cat, words in CATEGORY_KEYWORDS.items():
        s = sum(1 for w in words if w.lower() in title_lower)
        if s > 0:
            scores[cat] = s
    if not scores:
        return 'Общее'
    best = max(scores, key=scores.get)
    if scores[best] < 2 and best in ('Криминал', 'Наука и технологии', 'Здоровье'):
        for cat2, s2 in scores.items():
            if cat2 != best and s2 >= scores[best]:
                return cat2
    return best


def make_id(title):
    return hashlib.md5(title.encode('utf-8')).hexdigest()[:16]


def parse_feeds(max_per_feed=20):
    all_articles = []
    import socket
    old_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(8)

    for source, url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:max_per_feed]:
                title = entry.get('title', '').strip()
                if not title:
                    continue
                summary = entry.get('summary', entry.get('description', ''))
                summary = strip_html(summary)
                published = entry.get('published', entry.get('updated', ''))
                link = entry.get('link', '')
                try:
                    pub_dt = datetime(*entry.published_parsed[:6]) if entry.get('published_parsed') else None
                except Exception:
                    pub_dt = None
                article = {
                    'id': make_id(title),
                    'title': title,
                    'text': (summary or '')[:500],
                    'source': source,
                    'category': classify_title(title),
                    'published': pub_dt.isoformat() if pub_dt else published,
                    'published_ts': pub_dt,
                    'trust': TRUST_MAP.get(source, 0.65),
                    'relevance': 0.5,
                    'link': link,
                }
                all_articles.append(article)
        except Exception as e:
            print(f'Error parsing {source}: {e}')
    socket.setdefaulttimeout(old_timeout)
    return all_articles


def parse_to_dataframe(**kwargs):
    articles = parse_feeds(**kwargs)
    if not articles:
        return pd.DataFrame()
    return pd.DataFrame(articles)


if __name__ == '__main__':
    df = parse_to_dataframe()
    print(f'Parsed {len(df)} articles')
    print(df['category'].value_counts().to_string())
    print()
    print(df[['title', 'category', 'source']].head(10).to_string())
    df.to_csv('live_news.csv', index=False)
