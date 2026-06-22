import os
import pickle
import json

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'spark_model')

_model = None
_tfidf = None
_labels = None


def _load():
    global _model, _tfidf, _labels
    if _model is not None:
        return
    tfidf_path = os.path.join(MODEL_DIR, 'tfidf.pkl')
    model_path = os.path.join(MODEL_DIR, 'model.pkl')
    labels_path = os.path.join(MODEL_DIR, 'labels.json')
    if not os.path.exists(model_path):
        raise FileNotFoundError(f'Model not found at {model_path}. Run: python -m spark.train_model')
    with open(tfidf_path, 'rb') as f:
        _tfidf = pickle.load(f)
    with open(model_path, 'rb') as f:
        _model = pickle.load(f)
    with open(labels_path, 'r') as f:
        _labels = json.load(f)


def predict(titles):
    _load()
    X = _tfidf.transform(titles)
    return _model.predict(X).tolist()


def predict_with_confidence(titles):
    _load()
    X = _tfidf.transform(titles)
    preds = _model.predict(X)
    probas = _model.predict_proba(X)
    results = []
    for i, (pred, proba) in enumerate(zip(preds, probas)):
        max_prob = float(max(proba))
        results.append({
            'category': pred,
            'confidence': max_prob,
        })
    return results


def is_available():
    return os.path.exists(os.path.join(MODEL_DIR, 'model.pkl'))
