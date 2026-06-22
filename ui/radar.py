import streamlit as st
import pandas as pd
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLUSTERS_JSON = os.path.join(ROOT, 'data', 'clusters', 'clusters.json')

CAT_COLORS = {
    'Политика': '#e74c3c', 'Война и конфликты': '#c0392b', 'Экономика': '#27ae60',
    'Происшествия': '#f39c12', 'Криминал': '#8e44ad', 'Наука и технологии': '#2980b9',
    'Наука': '#2980b9', 'Спорт': '#16a085', 'Культура': '#d35400',
    'Культура и общество': '#d35400', 'Здоровье': '#2ecc71', 'Общее': '#95a5a6', 'Другое': '#95a5a6',
}

KEYWORDS = {
    'Политика': ['президент', 'премьер', 'министр', 'дума', 'закон', 'санкц',
                 'выбор', 'партия', 'власть', 'политик', 'депутат', 'лукшенко',
                 'навальн', 'трамп', 'зеленск', 'отставк', 'переговор', 'договор'],
    'Экономика': ['экономик', 'рынок', 'цена', 'акци', 'валют', 'бюджет',
                  'налог', 'ввп', 'бизнес', 'банк', 'кредит', 'инвест',
                  'нефт', 'млрд', 'млн', 'стоимость', 'компани'],
    'Криминал': ['убий', 'убил', 'задержал', 'арестов', 'суд', 'прокурор',
                 'полиц', 'уголовн', 'преступлен', 'кража', 'стрельб',
                 'фсб', 'мвд', 'приговор', 'нападен', 'выстрелил'],
    'Происшествия': ['авари', 'катастроф', 'пожар', 'наводнен', 'взрыв',
                     'пострадал', 'дтп', 'утонул', 'горел', 'обруш',
                     'вертолет', 'самолет', 'аэропорт', 'рейс'],
    'Наука': ['учен', 'исследов', 'открыт', 'наук', 'вакцин', 'генн',
              'космос', 'ракет', 'климат', 'физик', 'биолог'],
    'Спорт': ['спорт', 'матч', 'чемпион', 'олимпи', 'футбол', 'хоккей',
              'теннис', 'клуб', 'лига', 'турнир', 'медал', 'лыж'],
    'Культура': ['кино', 'фильм', 'сериал', 'музык', 'театр', 'книг',
                 'актер', 'режиссер', 'премь', 'фестивал', 'музе', 'умер'],
    'Здоровье': ['здоров', 'врач', 'больниц', 'лечени', 'болезн', 'вирус',
                 'рак', 'ковид', 'минздрав', 'хирург', 'вакцин'],
    'Война и конфликты': ['войн', 'конфликт', 'удар', 'обстрел', 'бомб',
                          'ракет', 'всу', 'бпла', 'дрон', 'миноборо',
                          'военн', 'эвакуац', 'израиль', 'хамас'],
    'Технологии': ['технолог', 'компьютер', 'интернет', 'приложен', 'робот',
                   'искусственн', 'кибер', 'цифров'],
}


def classify_title(title):
    title_lower = str(title).lower()
    scores = {}
    for cat, words in KEYWORDS.items():
        s = sum(1 for w in words if w in title_lower)
        if s > 0:
            scores[cat] = s
    return max(scores, key=scores.get) if scores else 'Общее'


RUSSIAN_STOP_TEXT = (
    'и в на с по к о из за от не но а что как это он она они бы ли же ну да нет то так все его её их себя свой вам нас мы ты вы для при об до '
    'из-за более будет были был была было бы '
    'первый первая первое первых второй вторая второе вторых '
    'новых новый новые новая новое '
    'больше самый самая самые большой большая большие '
    'стал стала стали '
    'могут может будут '
    'которые который которая которое которых которого '
    'этого этой эти этот эта это '
    'свой свои своя свое своих своего '
    'после перед между во время когда где чем '
    'делегации делегация стороны стороны '
    'первый второй третий'
)
RUSSIAN_STOP = set(RUSSIAN_STOP_TEXT.split())


def extract_keywords(title):
    words = set()
    for w in title.lower().split():
        w = w.strip('.,!?;:«»"()-')
        if len(w) > 4 and w not in RUSSIAN_STOP:
            words.add(w)
    return words


def cluster_rss_articles(articles_df, n_clusters=10):
    try:
        titles = articles_df['title'].fillna('').tolist()
        n = len(titles)
        if n < 4:
            return list(range(n))

        kw_sets = [extract_keywords(t) for t in titles]

        assigned = [-1] * n
        cluster_id = 0
        min_overlap = 3

        for i in range(n):
            if assigned[i] != -1:
                continue
            assigned[i] = cluster_id
            for j in range(i + 1, n):
                if assigned[j] != -1:
                    continue
                if not kw_sets[i] or not kw_sets[j]:
                    continue
                overlap = len(kw_sets[i] & kw_sets[j])
                if overlap >= min_overlap:
                    assigned[j] = cluster_id
            cluster_id += 1

        return assigned

    except Exception as e:
        st.warning(f'Кластеризация не удалась: {e}')
        return list(range(len(articles_df)))


def load_clusters():
    with open(CLUSTERS_JSON, 'r', encoding='utf-8') as f:
        return json.load(f)


def build_clusters_from_df(df, cluster_col='category'):
    clusters = []
    for cat in sorted(df[cluster_col].unique()):
        cat_df = df[df[cluster_col] == cat]
        sources = cat_df['source'].value_counts().to_dict()
        sources_list = [s for s, c in sources.items() if s and str(s).strip()]
        multi_source = len(sources_list) > 1

        articles = []
        for _, row in cat_df.iterrows():
            articles.append({
                'title': str(row.get('title', ''))[:200],
                'source': str(row.get('source', '')),
                'category': str(row.get('category', '')),
                'trust': float(row.get('trust', 0.75)),
                'published': str(row.get('published', '')),
                'text': str(row.get('text', ''))[:500],
                'link': str(row.get('link', '')),
            })

        clusters.append({
            'id': len(clusters),
            'size': len(cat_df),
            'category': cat_df['category'].mode().iloc[0] if 'category' in cat_df and len(cat_df) > 0 else cat,
            'sources': sources_list,
            'multi_source': multi_source,
            'avg_trust': float(cat_df['trust'].mean()),
            'articles': sorted(articles, key=lambda x: -x['trust']),
        })

    clusters.sort(key=lambda c: (-c['multi_source'], -c['size']))
    return clusters


def render_radar():
    st.markdown('''<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">''', unsafe_allow_html=True)
    st.title('Новостной радар')
    st.caption('Сравнение подачи разных СМИ об одном событии. Spark MLlib кластеризует статьи.')

    source = st.radio(
        'Источник',
        ['RSS (свежие)', 'Архив (CSV)'],
        horizontal=True, key='radar_source'
    )

    if source == 'RSS (свежие)':
        from mongo_cache import is_available as mongo_ok, save_articles, load_articles
        from datetime import datetime

        rss_df = load_articles(max_age_minutes=60)

        if rss_df is None or rss_df.empty:
            with st.spinner('Загрузка RSS...'):
                from rss_parser import parse_to_dataframe
                rss_df = parse_to_dataframe(max_per_feed=20)

                if not rss_df.empty:
                    rss_df['fetched_at'] = datetime.utcnow().isoformat()
                    if mongo_ok():
                        save_articles(rss_df)

        if rss_df is None or rss_df.empty:
            st.error('RSS не вернул данных')
            return

        rss_df['category'] = rss_df['title'].apply(classify_title)
        rss_df['trust'] = pd.to_numeric(rss_df['trust'], errors='coerce').fillna(0.75)
        rss_df['link'] = rss_df.get('link', '')

        with st.spinner('Spark MLlib кластеризация...'):
            rss_df['cluster'] = cluster_rss_articles(rss_df, n_clusters=min(10, max(2, len(rss_df) // 3)))
            clusters = build_clusters_from_df(rss_df, cluster_col='cluster')

    else:
        clusters = load_clusters()

    multi = [c for c in clusters if c['multi_source'] and c['size'] >= 2]

    if not multi:
        st.info('Нет кластеров с несколькими источниками')
        return

    events_count = len(multi)
    articles_count = sum(c["size"] for c in multi)

    st.markdown(f'''
    <div style="display:flex;gap:16px;margin-bottom:18px;">
        <div style="flex:1;background:#f8f9fa;border-radius:10px;padding:14px 18px;text-align:center;">
            <div style="font-size:1.6em;font-weight:700;color:#2c3e50;">{events_count}</div>
            <div style="font-size:0.78em;color:#7f8c8d;">Событий</div>
        </div>
        <div style="flex:1;background:#f8f9fa;border-radius:10px;padding:14px 18px;text-align:center;">
            <div style="font-size:1.6em;font-weight:700;color:#2c3e50;">{articles_count}</div>
            <div style="font-size:0.78em;color:#7f8c8d;">Статей</div>
        </div>
    </div>
    ''', unsafe_allow_html=True)

    col_filter, col_sort = st.columns(2)
    with col_filter:
        categories = sorted(set(c['category'] for c in multi))
        sel_cat = st.selectbox('Фильтр', ['Все'] + categories)
    with col_sort:
        sort_by = st.radio('Сортировка', ['По источникам', 'По размеру'], horizontal=True)

    if sel_cat != 'Все':
        multi = [c for c in multi if c['category'] == sel_cat]

    if sort_by == 'По источникам':
        multi.sort(key=lambda c: (-len(c['sources']), -c['size']))
    else:
        multi.sort(key=lambda c: -c['size'])

    for cluster in multi:
        cat = cluster['category']
        cat_color = CAT_COLORS.get(cat, '#7f8c8d')
        sources_count = len(cluster['sources'])
        articles = cluster['articles']

        best = max(articles, key=lambda a: a.get('trust', 0))
        summary_text = best.get('text', '').strip()
        if not summary_text:
            summary_text = best.get('title', '')

        st.markdown(f'''
        <div style="background:#f8f9fa;border-radius:12px;padding:18px;margin-bottom:16px;border-left:5px solid {cat_color};">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <h3 style="margin:0;color:#1a1a2e;font-size:1.1em;">{cat}</h3>
                <span style="background:{cat_color};color:white;padding:3px 12px;border-radius:14px;font-size:0.8em;">{sources_count} ист.</span>
            </div>
            <div style="margin-top:6px;font-size:0.82em;color:#888;">{cluster["size"]} статей</div>
            <div style="margin-top:10px;padding:10px 14px;background:white;border-radius:8px;font-size:0.88em;color:#333;line-height:1.5;">
                {summary_text[:300]}{'…' if len(summary_text) > 300 else ''}
            </div>
        </div>
        ''', unsafe_allow_html=True)

        for article in articles[:10]:
            trust_pct = int(article.get('trust', 0.75) * 100)
            source_name = article.get('source', '')
            title = article.get('title', '')[:150]
            link = article.get('link', '')
            published = article.get('published', '')

            time_html = ''
            if published:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(published.replace('Z', '+00:00'))
                    time_html = dt.strftime('%d.%m %H:%M')
                except Exception:
                    time_html = published[:16]

            link_html = f'<a href="{link}" target="_blank" style="color:{cat_color};text-decoration:none;font-size:0.82em;"><i class="fa-solid fa-arrow-up-right-from-square"></i> полная новость</a>' if link else ''

            meta_parts = []
            if time_html:
                meta_parts.append(f'<span style="color:#888;">{time_html}</span>')
            meta_parts.append(f'<span style="background:{cat_color};color:white;padding:2px 8px;border-radius:10px;font-size:0.75em;">{source_name}</span>')
            meta_parts.append(f'<span style="font-size:0.78em;color:#888;">Trust: {trust_pct}%</span>')
            meta_html = ' &nbsp; '.join(meta_parts)

            st.markdown(f'''
            <div style="background:white;border-radius:8px;padding:12px 16px;margin-bottom:6px;border-left:3px solid {cat_color};box-shadow:0 1px 3px rgba(0,0,0,0.04);">
                <div style="font-size:0.92em;color:#1a1a2e;margin-bottom:4px;">{title}</div>
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px;">
                    <div style="font-size:0.82em;">{meta_html}</div>
                    <div>{link_html}</div>
                </div>
            </div>
            ''', unsafe_allow_html=True)

        if len(articles) > 10:
            with st.expander(f'+{len(articles) - 10} ещё'):
                for a in articles[10:]:
                    a_link = a.get('link', '')
                    a_title = a.get('title', '')[:100]
                    a_src = a.get('source', '')
                    if a_link:
                        st.markdown(f'- **{a_src}**: [{a_title}]({a_link})')
                    else:
                        st.markdown(f'- **{a_src}**: {a_title}')

        st.markdown('')
