from pyspark.sql import SparkSession
from pyspark.sql.functions import col, udf
from pyspark.sql.types import StringType, ArrayType, FloatType
import pandas as pd

MODEL_DIR = 'data/spark_model'


def get_spark():
    import os
    os.environ['PYSPARK_SUBMIT_ARGS'] = '--conf spark.driver.extraJavaOptions="--add-opens java.base/javax.security.auth=ALL-UNNAMED --add-opens java.base/java.lang=ALL-UNNAMED" pyspark-shell'

    return SparkSession.builder \
        .appName('NewsBalance-Predict') \
        .config('spark.driver.memory', '1g') \
        .config('spark.sql.shuffle.partitions', '2') \
        .config('spark.ui.enabled', 'false') \
        .config('spark.driver.extraJavaOptions', '--add-opens java.base/javax.security.auth=ALL-UNNAMED --add-opens java.base/java.lang=ALL-UNNAMED') \
        .getOrCreate()


def load_model(spark):
    from pyspark.ml import PipelineModel
    return PipelineModel.load(MODEL_DIR)


def predict_categories(model, spark, titles):
    df = spark.createDataFrame([(t,) for t in titles], ['title'])
    result = model.transform(df)
    rows = result.select('title', 'prediction').collect()
    return [int(row['prediction']) for row in rows]


def predict_with_labels(model, spark, pandas_df):
    if pandas_df.empty:
        return pandas_df

    spark_df = spark.createDataFrame(
        pandas_df[['title']].fillna('')
    )

    result = model.transform(spark_df)
    predictions = result.select('prediction').collect()
    label_names = result.select('label').collect()

    stages = model.stages
    indexer = None
    for s in stages:
        if hasattr(s, 'labels'):
            indexer = s
            break

    if indexer is not None:
        labels = indexer.labels
        pandas_df = pandas_df.copy()
        pandas_df['ml_category'] = [
            labels[int(row['prediction'])] if int(row['prediction']) < len(labels) else 'Общее'
            for row in predictions
        ]
    else:
        pandas_df = pandas_df.copy()
        pandas_df['ml_category'] = [str(int(row['prediction'])) for row in predictions]

    return pandas_df
