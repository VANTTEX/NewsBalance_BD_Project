from pyspark.sql import SparkSession
from pyspark.ml import Pipeline
from pyspark.ml.feature import Tokenizer, HashingTF, IDF
from pyspark.ml.clustering import KMeans
from pyspark.sql.functions import col, lower, lit, when
import pandas as pd
import os
import json

CSV_PATH = 'russian_news_clean.csv'
CLUSTERS_DIR = 'data/clusters'
MODEL_DIR = 'data/spark_model'
NUM_CLUSTERS = 50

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


def build_label_expr():
    expr = lit('Общее')
    for cat, words in KEYWORDS.items():
        cond = lit(False)
        for w in words:
            cond = cond | lower(col('title')).contains(w)
        expr = when(cond, lit(cat)).otherwise(expr)
    return expr


def main():
    print('=== Новостной радар: кластеризация ===')

    print('\n--- Шаг 1: Загрузка CSV (pandas - правильные колонки) ---')
    pdf = pd.read_csv(CSV_PATH)
    pdf = pdf.dropna(subset=['title'])
    pdf['trust'] = pd.to_numeric(pdf['trust'], errors='coerce').fillna(0.75)
    pdf['source'] = pdf['source'].fillna('')
    pdf['text'] = pdf['text'].fillna('')
    pdf['published'] = pdf['published'].fillna('')
    total = len(pdf)
    print(f'Загружено {total} записей')
    print(f'Trust: {pdf["trust"].min():.2f} - {pdf["trust"].max():.2f}')

    print('\n--- Шаг 2: Spark MLlib - TF-IDF + KMeans ---')
    spark = SparkSession.builder \
        .appName('NewsBalance-Radar') \
        .config('spark.driver.memory', '2g') \
        .config('spark.sql.shuffle.partitions', '2') \
        .config('spark.ui.enabled', 'false') \
        .getOrCreate()
    spark.sparkContext.setLogLevel('ERROR')

    df = spark.read.csv(CSV_PATH, header=True, inferSchema=True)
    df = df.dropna(subset=['title'])

    tokenizer = Tokenizer(inputCol='title', outputCol='words')
    hashing_tf = HashingTF(inputCol='words', outputCol='raw_features', numFeatures=4096)
    idf = IDF(inputCol='raw_features', outputCol='features')
    kmeans = KMeans(k=NUM_CLUSTERS, seed=42, featuresCol='features', predictionCol='cluster')

    pipeline = Pipeline(stages=[tokenizer, hashing_tf, idf, kmeans])
    model = pipeline.fit(df)
    clustered = model.transform(df)

    clusters_pd = clustered.select('title', 'cluster').toPandas()
    spark.stop()
    print('Spark остановлен')

    print('\n--- Step 3: Merge with pandas (correct trust and source) ---')
    pdf['cluster'] = clusters_pd['cluster'].values

    print('\n--- Шаг 4: Формирование кластеров ---')
    clusters = []
    for cluster_id in sorted(pdf['cluster'].unique()):
        cluster_df = pdf[pdf['cluster'] == cluster_id]

        sources = cluster_df['source'].value_counts().to_dict()
        sources_list = [s for s, c in sources.items() if s and s.strip()]
        multi_source = len(sources_list) > 1

        category = cluster_df['category'].mode().iloc[0] if len(cluster_df) > 0 else 'Другое'

        articles = []
        for _, row in cluster_df.iterrows():
            articles.append({
                'title': str(row['title'])[:200],
                'source': str(row['source']),
                'category': str(row['category']),
                'trust': float(row['trust']),
                'published': str(row.get('published', '')),
                'text': str(row.get('text', ''))[:500],
                'link': str(row.get('link', '')),
            })

        clusters.append({
            'id': int(cluster_id),
            'size': len(cluster_df),
            'category': category,
            'sources': sources_list,
            'multi_source': multi_source,
            'avg_trust': float(cluster_df['trust'].mean()),
            'articles': sorted(articles, key=lambda x: -x['trust']),
        })

    clusters.sort(key=lambda c: (-c['multi_source'], -c['size']))

    multi = [c for c in clusters if c['multi_source'] and c['size'] >= 3]
    print(f'Кластеров: {len(clusters)}, мульти-источниковых (>=3 статей): {len(multi)}')

    print('\n--- Шаг 5: Сохранение ---')
    os.makedirs(CLUSTERS_DIR, exist_ok=True)
    with open(os.path.join(CLUSTERS_DIR, 'clusters.json'), 'w', encoding='utf-8') as f:
        json.dump(clusters, f, ensure_ascii=False, indent=2)

    print(f'Сохранено в {CLUSTERS_DIR}/clusters.json')
    print('=== Готово ===')


if __name__ == '__main__':
    main()
