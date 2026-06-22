from pyspark.sql import SparkSession
from pyspark.sql.functions import lower, lit, when, col
import pandas as pd
import os
import json
import pickle

CSV_PATH = 'russian_news_clean.csv'
MODEL_DIR = 'data/spark_model'
RESULTS_DIR = 'data'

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
    print('=== Шаг 1: Spark - загрузка CSV ===')
    spark = SparkSession.builder \
        .appName('NewsBalance-ML') \
        .config('spark.driver.memory', '2g') \
        .config('spark.sql.shuffle.partitions', '2') \
        .config('spark.ui.enabled', 'false') \
        .getOrCreate()
    spark.sparkContext.setLogLevel('ERROR')

    df = spark.read.csv(CSV_PATH, header=True, inferSchema=True)
    df = df.dropna(subset=['title'])
    total = df.count()
    print(f'Spark загрузил {total} записей')

    print('=== Шаг 2: Spark - классификация ===')
    df = df.withColumn('category', build_label_expr())

    print('=== Шаг 3: Spark -> Pandas (только title + category) ===')
    cats_pdf = df.select('title', 'category').toPandas()
    print(f'Получено {len(cats_pdf)} категорий из Spark')

    spark.stop()
    print('Spark остановлен')

    print('=== Шаг 4: Объединение с pandas DataFrame ===')
    pdf = pd.read_csv(CSV_PATH)
    pdf = pdf.dropna(subset=['title'])
    pdf = pdf.head(len(cats_pdf)).copy()
    pdf['category'] = cats_pdf['category'].values

    pdf['trust'] = pd.to_numeric(pdf['trust'], errors='coerce').fillna(0.75)
    pdf['source'] = pdf['source'].fillna('')

    print('\nРаспределение категорий:')
    for cat, cnt in pdf['category'].value_counts().items():
        print(f'  {cat}: {cnt} ({cnt/len(pdf)*100:.1f}%)')

    print('\n=== Шаг 5: Сохранение Parquet ===')
    parquet_dir = os.path.join(RESULTS_DIR, 'parquet')
    os.makedirs(parquet_dir, exist_ok=True)
    out_df = pdf[['title', 'category', 'source', 'trust']].copy()
    out_df['text'] = pdf['text'].fillna('') if 'text' in pdf else ''
    out_df['relevance'] = 0.5
    out_df['published'] = pdf['published'].fillna('')
    out_df['link'] = ''
    out_df.to_parquet(os.path.join(parquet_dir, 'news.parquet'), index=False)
    print(f'Parquet: {len(out_df)} строк, trust: {out_df["trust"].min():.2f}-{out_df["trust"].max():.2f}')

    print('\n=== Шаг 6: Python ML (scikit-learn) ===')
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, f1_score, classification_report

    X = pdf['title'].fillna('')
    y = pdf['category']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print(f'Train: {len(X_train)}, Test: {len(X_test)}')

    tfidf = TfidfVectorizer(max_features=10000, ngram_range=(1, 2), sublinear_tf=True)
    X_train_tfidf = tfidf.fit_transform(X_train)
    X_test_tfidf = tfidf.transform(X_test)

    model = LogisticRegression(max_iter=200, C=1.0, random_state=42, n_jobs=-1)
    model.fit(X_train_tfidf, y_train)

    y_pred = model.predict(X_test_tfidf)
    acc = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average='weighted')

    print(f'\nAccuracy: {acc:.4f}')
    print(f'F1 Score: {f1:.4f}')
    print(classification_report(y_test, y_pred))

    print('=== Шаг 7: Сохранение ML модели ===')
    os.makedirs(MODEL_DIR, exist_ok=True)
    with open(os.path.join(MODEL_DIR, 'tfidf.pkl'), 'wb') as f:
        pickle.dump(tfidf, f)
    with open(os.path.join(MODEL_DIR, 'model.pkl'), 'wb') as f:
        pickle.dump(model, f)
    with open(os.path.join(MODEL_DIR, 'labels.json'), 'w') as f:
        json.dump(list(model.classes_), f)
    print(f'Model saved to {MODEL_DIR}')
    print(f'\nИтого: Spark классифицировал {total} записей, sklearn Accuracy={acc:.2%}, F1={f1:.2%}')


if __name__ == '__main__':
    main()
