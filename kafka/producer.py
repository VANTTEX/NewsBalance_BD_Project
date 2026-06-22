import csv
import json
import time
from kafka import KafkaProducer

TOPIC = 'news'
CSV_PATH = 'russian_news_clean.csv'  # placed in project root
BOOTSTRAP = 'localhost:9092'

producer = KafkaProducer(bootstrap_servers=BOOTSTRAP,
                         value_serializer=lambda v: json.dumps(v).encode('utf-8'))

def stream_csv(delay=0.1, max_msgs=None):
    with open(CSV_PATH, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        count = 0
        for row in reader:
            msg = {
                'id': row.get('id'),
                'title': row.get('title'),
                'text': row.get('text'),
                'source': row.get('source'),
                'category': row.get('category'),
                'published': row.get('published'),
                'trust': float(row.get('trust', 0.75))
            }
            producer.send(TOPIC, msg)
            count += 1
            if max_msgs and count >= max_msgs:
                break
            time.sleep(delay)
    producer.flush()

if __name__ == '__main__':
    print('Streaming to topic', TOPIC)
    stream_csv()