from pymongo import MongoClient
from datetime import datetime
import json

MONGO_URI = 'mongodb://localhost:27017'
DB_NAME = 'newsbalance'
COLLECTION_ARTICLES = 'articles'
COLLECTION_CLUSTERS = 'clusters'

_client = None


def get_client():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    return _client


def get_db():
    return get_client()[DB_NAME]


def is_available():
    try:
        get_client().server_info()
        return True
    except Exception:
        return False


def save_articles(df):
    db = get_db()
    col = db[COLLECTION_ARTICLES]
    col.drop()

    records = df.to_dict('records')
    for r in records:
        for k, v in r.items():
            if pd.isna(v):
                r[k] = None
            elif isinstance(v, (pd.Timestamp, datetime)):
                r[k] = v.isoformat()

    col.insert_many(records)
    col.create_index('source')
    col.create_index('category')
    col.create_index('fetched_at')
    return len(records)


def load_articles(max_age_minutes=30):
    db = get_db()
    col = db[COLLECTION_ARTICLES]

    count = col.estimated_document_count()
    if count == 0:
        return None

    cutoff = datetime.utcnow()
    from datetime import timedelta
    cutoff = cutoff - timedelta(minutes=max_age_minutes)

    import pandas as pd
    cursor = col.find({'fetched_at': {'$gte': cutoff.isoformat()}})
    df = pd.DataFrame(list(cursor))

    if '_id' in df.columns:
        df = df.drop(columns=['_id'])

    if df.empty:
        return None

    return df


def save_clusters(clusters):
    db = get_db()
    col = db[COLLECTION_CLUSTERS]
    col.drop()
    col.insert_many(clusters)
    return len(clusters)


def load_clusters():
    db = get_db()
    col = db[COLLECTION_CLUSTERS]
    return list(col.find({}, {'_id': 0}))


import pandas as pd
