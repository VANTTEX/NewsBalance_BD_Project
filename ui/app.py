import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import sys
import html as _html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ranker.diet_ranker import score, filter_and_rank, MODE_DESCRIPTIONS
PARQUET = os.path.join(ROOT, 'data', 'parquet', 'news.parquet')
CSV = os.path.join(ROOT, 'russian_news_clean.csv')

st.set_page_config(page_title='NewsBalance', page_icon='\U0001f4f0', layout='wide')

st.markdown('''<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">''', unsafe_allow_html=True)

page = st.radio('', ['Лента новостей', 'Новостной радар'], horizontal=True, label_visibility='collapsed')

if page == 'Новостной радар':
    from ui.radar import render_radar
    render_radar()
    st.stop()

CAT_COLORS = {
    'Политика': '#e74c3c',
    'Война и конфликты': '#c0392b',
    'Экономика': '#27ae60',
    'Происшествия': '#f39c12',
    'Происшествия (ДТП и катастрофы)': '#e67e22',
    'Криминал': '#8e44ad',
    'Наука и технологии': '#2980b9',
    'Наука': '#2980b9',
    'Спорт': '#16a085',
    'Культура': '#d35400',
    'Культура и общество': '#d35400',
    'Здоровье': '#2ecc71',
    'Общее': '#95a5a6',
    'Другое': '#95a5a6',
}

DEFAULT_COLOR = '#7f8c8d'

st.markdown("""
<style>
    .article-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 18px;
        margin-bottom: 14px;
        border-left: 4px solid #ccc;
    }
    .article-card h4 { margin: 0 0 6px 0; color: #1a1a2e; font-size: 1.05em; }
    .article-meta { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 6px; font-size: 0.82em; color: #555; align-items: center; }
    .badge { padding: 2px 9px; border-radius: 14px; font-size: 0.78em; color: #fff; }
    .badge-src { background: #7f8c8d; }
    .badge-score { background: #27ae60; }
    .trust-bar { height: 5px; border-radius: 3px; background: #e0e0e0; margin-top: 6px; }
    .trust-fill { height: 100%; border-radius: 3px; background: linear-gradient(90deg, #e74c3c, #f39c12, #27ae60); }
    .summary-box {
        background: #f0f4f8;
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 20px;
        display: flex;
        gap: 24px;
        flex-wrap: wrap;
    }
    .summary-item { text-align: center; min-width: 100px; }
    .summary-num { font-size: 1.6em; font-weight: 700; color: #2c3e50; }
    .summary-lbl { font-size: 0.78em; color: #7f8c8d; }
</style>
""", unsafe_allow_html=True)

st.title('NewsBalance')
st.caption('\u0418\u043d\u0444\u043e\u0440\u043c\u0430\u0446\u0438\u043e\u043d\u043d\u0430\u044f \u0434\u0438\u0435\u0442\u0430 \u2014 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u0438\u0440\u0443\u0439\u0442\u0435 \u0431\u0430\u043b\u0430\u043d\u0441 \u043d\u043e\u0432\u043e\u0441\u0442\u0435\u0439')

col1, col2 = st.columns(2)

with col1:
    mode = st.selectbox(
        'Режим',
        ['top', 'chronology', 'balance', 'trusted'],
        format_func=lambda x: {
            'top': 'Топ',
            'chronology': 'Хронология',
            'balance': 'Баланс',
            'trusted': 'Доверие'
        }[x]
    )

with col2:
    data_source = st.radio(
        'Источник данных',
        ['RSS (онлайн)', 'Архив (CSV)'],
        horizontal=True
    )

if data_source == 'RSS (онлайн)':
    from datetime import datetime
    from mongo_cache import is_available as mongo_ok, save_articles, load_articles

    df = load_articles(max_age_minutes=60)

    if df is None or df.empty:
        with st.spinner('\u0417\u0430\u0433\u0440\u0443\u0437\u043a\u0430 RSS...'):
            from rss_parser import parse_to_dataframe
            df = parse_to_dataframe(max_per_feed=20)

            if not df.empty:
                df['fetched_at'] = datetime.utcnow().isoformat()
                if mongo_ok():
                    save_articles(df)

    if df is not None and not df.empty:
        for c in ['relevance', 'published_ts']:
            if c not in df.columns:
                df[c] = 0.5 if c == 'relevance' else None
        try:
            from spark.ml_predict import predict, is_available
            if is_available():
                preds = predict(df['title'].fillna('').tolist())
                df['ml_category'] = preds
        except Exception:
            pass
    else:
        df = pd.read_csv(CSV)
else:
    @st.cache_data(ttl=600)
    def load_csv():
        try:
            return pd.read_parquet(PARQUET)
        except Exception:
            return pd.read_csv(CSV)

    df = load_csv()

for c in ['relevance', 'trust', 'link']:
    if c not in df.columns:
        df[c] = 0.5 if c == 'relevance' else (0.75 if c == 'trust' else '')

df['trust'] = pd.to_numeric(df['trust'], errors='coerce').fillna(0.75)
df['relevance'] = pd.to_numeric(df['relevance'], errors='coerce').fillna(0.5)

res = filter_and_rank(df, mode=mode, top_n=len(df))

st.info(MODE_DESCRIPTIONS.get(mode, ''))

col_sort, col_filter, col_show = st.columns([1, 1, 1])

with col_sort:
    sort_by = st.selectbox(
        'Сортировка',
        ['score', 'category', 'date', 'trust', 'source'],
        format_func=lambda x: {
            'score': 'По Score',
            'category': 'По теме',
            'date': 'По дате',
            'trust': 'По Trust',
            'source': 'По источнику'
        }[x]
    )

with col_filter:
    categories = sorted(res['category'].unique())
    sel_cat = st.selectbox('Фильтр по теме', ['Все'] + list(categories))

with col_show:
    per_page = 10

if sel_cat != 'Все':
    res = res[res['category'] == sel_cat]

if 'score' not in res.columns:
    res['score'] = 0.0

if sort_by == 'score':
    res = res.sort_values('score', ascending=False)
elif sort_by == 'category':
    res = res.sort_values('category')
elif sort_by == 'date':
    res = res.sort_values('published', ascending=False, na_position='last')
elif sort_by == 'trust':
    res = res.sort_values('trust', ascending=False)
elif sort_by == 'source':
    res = res.sort_values('source')

total = len(df)
total_res = len(res)
max_page = max(1, (total_res + per_page - 1) // per_page)

if 'page' not in st.session_state:
    st.session_state.page = 1
if st.session_state.page > max_page:
    st.session_state.page = max_page

def render_pagination(location):
    pg = st.session_state.page
    mp = max_page
    if mp <= 1:
        return

    page_numbers = []
    if mp <= 7:
        page_numbers = list(range(1, mp + 1))
    else:
        page_numbers = [1]
        if pg > 3:
            page_numbers.append('...')
        for i in range(max(2, pg - 1), min(mp, pg + 2) + 1):
            if i not in page_numbers:
                page_numbers.append(i)
        if pg < mp - 2:
            page_numbers.append('...')
        if mp not in page_numbers:
            page_numbers.append(mp)

    nav_cols = st.columns([1] + [0.6] * len(page_numbers) + [1])

    with nav_cols[0]:
        if pg > 1:
            if st.button('\u25c0', key=f'prev_{location}_{pg}', use_container_width=True):
                st.session_state.page = pg - 1
                st.rerun()

    for idx, pn in enumerate(page_numbers):
        with nav_cols[idx + 1]:
            if pn == '...':
                st.markdown('<div style="text-align:center;padding:6px 0;color:#999;">...</div>', unsafe_allow_html=True)
            else:
                is_current = pn == pg
                label = f'**{pn}**' if is_current else str(pn)
                btn_type = 'primary' if is_current else 'secondary'
                if st.button(label, key=f'p{pn}_{location}_{pg}', use_container_width=True, type=btn_type):
                    st.session_state.page = pn
                    st.rerun()

    with nav_cols[-1]:
        if pg < mp:
            if st.button('\u25b6', key=f'next_{location}_{pg}', use_container_width=True):
                st.session_state.page = pg + 1
                st.rerun()

page = st.session_state.page
start = (page - 1) * per_page
end = start + per_page
page_items = res.iloc[start:end]

st.markdown(
    f'<div class="summary-box">'
    f'<div class="summary-item"><div class="summary-num">{total}</div><div class="summary-lbl">\u0412\u0441\u0435\u0433\u043e \u043d\u043e\u0432\u043e\u0441\u0442\u0435\u0439</div></div>'
    f'<div class="summary-item"><div class="summary-num">{total_res}</div><div class="summary-lbl">\u0412 \u0432\u044b\u0431\u043e\u0440\u043a\u0435</div></div>'
    f'<div class="summary-item"><div class="summary-num">{page}/{max_page}</div><div class="summary-lbl">\u0421\u0442\u0440\u0430\u043d\u0438\u0446\u0430</div></div>'
    f'<div class="summary-item"><div class="summary-num">{res["category"].nunique()}</div><div class="summary-lbl">\u0422\u0435\u043c</div></div>'
    f'<div class="summary-item"><div class="summary-num">{res["source"].nunique()}</div><div class="summary-lbl">\u0418\u0441\u0442\u043e\u0447\u043d\u0438\u043a\u043e\u0432</div></div>'
    f'</div>',
    unsafe_allow_html=True
)

render_pagination('top')

col_chart, col_cards = st.columns([1, 2])

with col_chart:
    st.subheader('Темы')
    cats = res['category'].value_counts()
    colors = [CAT_COLORS.get(c, DEFAULT_COLOR) for c in cats.index]
    fig = px.pie(names=cats.index, values=cats.values, color=cats.index,
                 color_discrete_map=CAT_COLORS)
    fig.update_traces(textposition='inside', textinfo='percent+label')
    fig.update_layout(showlegend=False, height=350, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader('Trust по источникам')
    tb = res.groupby('source')['trust'].mean().sort_values(ascending=True)
    fig2 = go.Figure(go.Bar(x=tb.values, y=tb.index, orientation='h',
                            marker_color=[CAT_COLORS.get('\u042d\u043a\u043e\u043d\u043e\u043c\u0438\u043a\u0430')] * len(tb)))
    fig2.update_layout(height=280, margin=dict(t=10, b=30, l=10, r=10))
    st.plotly_chart(fig2, use_container_width=True)

with col_cards:
    st.subheader(f'Новости ({start+1}–{min(end, total_res)} из {total_res})')

    for _, row in page_items.iterrows():
        title = _html.escape(str(row.get('title', '')))
        source = str(row.get('source', '\u2014'))
        trust = float(row.get('trust', 0.75))
        cat = str(row.get('category', ''))
        sc = row.get('score', 0)
        tp = int(trust * 100)
        txt = _html.escape(str(row.get('text', '')))[:150]
        cat_color = CAT_COLORS.get(cat, DEFAULT_COLOR)

        pub = row.get('published', '')
        if pd.notna(pub) and pub:
            try:
                dt = pd.to_datetime(pub)
                if dt.tzinfo is None:
                    dt = dt + pd.Timedelta(hours=3)
                date_str = dt.strftime('%d.%m.%Y %H:%M')
            except Exception:
                date_str = ''
        else:
            date_str = ''

        link = str(row.get('link', ''))
        link_html = f'<a href="{_html.escape(link)}" target="_blank" style="color:{cat_color};font-size:0.82em;text-decoration:none;font-weight:500;"><i class="fa-solid fa-arrow-up-right-from-square"></i> Читать</a>' if link else ''

        st.markdown(
            f'<div class="article-card" style="border-left-color:{cat_color};">'
            f'<h4>{title}</h4>'
            '<div class="article-meta">'
            f'<span class="badge" style="background:{cat_color};">{cat}</span>'
            f'<span class="badge badge-src">{source}</span>'
            f'<span class="badge badge-score"><i class="fa-solid fa-star"></i> {sc:.2f}</span>'
            f'<span style="color:#999;font-size:0.82em;"><i class="fa-regular fa-calendar"></i> {date_str}</span>'
            f'{link_html}'
            '</div>'
            f'<p style="color:#555;font-size:0.88em;margin-top:8px;">{txt}...</p>'
            f'<div class="trust-bar"><div class="trust-fill" style="width:{tp}%"></div></div>'
            f'<div style="font-size:0.72em;color:#999;margin-top:3px;">Trust: {tp}%</div>'
            '</div>',
            unsafe_allow_html=True
        )

st.markdown('---')
render_pagination('bottom')
