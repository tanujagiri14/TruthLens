"""
TruthLens Database Models & Data Access Layer
Handles CRUD operations, statistical aggregations, and fallback storage for news analyses.
"""

import uuid
from datetime import datetime, timezone
from bson.objectid import ObjectId
from database.mongo_client import MongoConnectionManager

# In-memory storage fallback if MongoDB is temporarily unavailable
_memory_history = []


def _format_doc(doc: dict) -> dict:
    """Formats a MongoDB document for JSON serialization."""
    if not doc:
        return {}
    formatted = dict(doc)
    if '_id' in formatted:
        formatted['id'] = str(formatted.pop('_id'))
    elif 'id' not in formatted:
        formatted['id'] = str(uuid.uuid4())

    if isinstance(formatted.get('timestamp'), datetime):
        formatted['timestamp_formatted'] = formatted['timestamp'].strftime('%b %d, %Y - %I:%M %p')
        formatted['timestamp'] = formatted['timestamp'].isoformat()
    return formatted


def save_analysis(record: dict) -> dict:
    """
    Saves an analysis record to MongoDB (or in-memory fallback).
    """
    manager = MongoConnectionManager.get_instance()
    db = manager.get_db()

    now = datetime.now(timezone.utc)
    doc = {
        'text_snippet': record.get('text_snippet', '')[:300],
        'full_text': record.get('full_text', ''),
        'prediction': record.get('prediction', 'Unknown'),
        'label_code': record.get('label_code', 0),
        'confidence': float(record.get('confidence', 0.0)),
        'probabilities': record.get('probabilities', {}),
        'linguistic_features': record.get('linguistic_features', {}),
        'top_indicators': record.get('top_indicators', []),
        'model_used': record.get('model_used', 'Logistic Regression'),
        'timestamp': now
    }

    if db is not None:
        try:
            result = db.analysis_history.insert_one(doc)
            doc['_id'] = result.inserted_id
            return _format_doc(doc)
        except Exception as e:
            # Fallback to memory
            pass

    # In-memory fallback
    doc['_id'] = str(uuid.uuid4())
    _memory_history.insert(0, doc)
    return _format_doc(doc)


def get_history(limit: int = 50, skip: int = 0, search_query: str = None, filter_label: str = None) -> list:
    """
    Retrieves analysis history sorted by timestamp descending with search and filter.
    """
    manager = MongoConnectionManager.get_instance()
    db = manager.get_db()

    if db is not None:
        try:
            query = {}
            if filter_label and filter_label.lower() in ['likely real', 'likely fake', 'real', 'fake']:
                if 'fake' in filter_label.lower():
                    query['prediction'] = 'Likely Fake'
                else:
                    query['prediction'] = 'Likely Real'

            if search_query and search_query.strip():
                query['$or'] = [
                    {'text_snippet': {'$regex': search_query.strip(), '$options': 'i'}},
                    {'full_text': {'$regex': search_query.strip(), '$options': 'i'}}
                ]

            cursor = db.analysis_history.find(query).sort('timestamp', -1).skip(skip).limit(limit)
            return [_format_doc(item) for item in cursor]
        except Exception:
            pass

    # Memory fallback
    results = list(_memory_history)
    if filter_label:
        fl = filter_label.lower()
        target = 'Likely Fake' if 'fake' in fl else 'Likely Real'
        results = [r for r in results if r.get('prediction') == target]

    if search_query:
        sq = search_query.lower()
        results = [r for r in results if sq in r.get('full_text', '').lower() or sq in r.get('text_snippet', '').lower()]

    return [_format_doc(item) for item in results[skip:skip + limit]]


def get_analysis_by_id(item_id: str) -> dict:
    """
    Fetches a single analysis record by ID.
    """
    manager = MongoConnectionManager.get_instance()
    db = manager.get_db()

    if db is not None:
        try:
            if ObjectId.is_valid(item_id):
                doc = db.analysis_history.find_one({'_id': ObjectId(item_id)})
                if doc:
                    return _format_doc(doc)
        except Exception:
            pass

    for item in _memory_history:
        if str(item.get('_id')) == item_id or str(item.get('id')) == item_id:
            return _format_doc(item)

    return {}


def delete_analysis(item_id: str) -> bool:
    """
    Deletes an analysis record by ID.
    """
    manager = MongoConnectionManager.get_instance()
    db = manager.get_db()

    if db is not None:
        try:
            if ObjectId.is_valid(item_id):
                res = db.analysis_history.delete_one({'_id': ObjectId(item_id)})
                return res.deleted_count > 0
        except Exception:
            pass

    global _memory_history
    initial_len = len(_memory_history)
    _memory_history = [
        item for item in _memory_history
        if str(item.get('_id')) != item_id and str(item.get('id')) != item_id
    ]
    return len(_memory_history) < initial_len


def clear_all_history() -> int:
    """
    Deletes all records from history.
    """
    manager = MongoConnectionManager.get_instance()
    db = manager.get_db()

    deleted_count = 0
    if db is not None:
        try:
            res = db.analysis_history.delete_many({})
            deleted_count = res.deleted_count
        except Exception:
            pass

    global _memory_history
    deleted_count += len(_memory_history)
    _memory_history = []
    return deleted_count


def get_dashboard_stats() -> dict:
    """
    Calculates aggregated summary statistics for the Dashboard:
    - Total analyses
    - Total predicted real
    - Total predicted fake
    - Average confidence score
    - Real vs Fake percentage
    - Recent distribution timeline
    """
    manager = MongoConnectionManager.get_instance()
    db = manager.get_db()

    if db is not None:
        try:
            total_count = db.analysis_history.count_documents({})
            fake_count = db.analysis_history.count_documents({'prediction': 'Likely Fake'})
            real_count = db.analysis_history.count_documents({'prediction': 'Likely Real'})

            # Average confidence aggregation
            pipeline = [
                {
                    '$group': {
                        '_id': None,
                        'avg_confidence': {'$avg': '$confidence'}
                    }
                }
            ]
            agg = list(db.analysis_history.aggregate(pipeline))
            avg_conf = round(agg[0]['avg_confidence'], 1) if agg else 0.0

            # Confidence range distribution
            high_conf = db.analysis_history.count_documents({'confidence': {'$gte': 85.0}})
            mid_conf = db.analysis_history.count_documents({'confidence': {'$gte': 65.0, '$lt': 85.0}})
            low_conf = db.analysis_history.count_documents({'confidence': {'$lt': 65.0}})

            # Recent 10 analyses
            recent = [_format_doc(doc) for doc in db.analysis_history.find().sort('timestamp', -1).limit(8)]

            real_pct = round((real_count / total_count * 100), 1) if total_count > 0 else 0.0
            fake_pct = round((fake_count / total_count * 100), 1) if total_count > 0 else 0.0

            return {
                'total_analyses': total_count,
                'real_count': real_count,
                'fake_count': fake_count,
                'real_percentage': real_pct,
                'fake_percentage': fake_pct,
                'average_confidence': avg_conf,
                'confidence_distribution': {
                    'high (>=85%)': high_conf,
                    'medium (65-84%)': mid_conf,
                    'low (<65%)': low_conf
                },
                'recent_analyses': recent,
                'database_status': manager.status()
            }
        except Exception:
            pass

    # Memory fallback calculation
    total_count = len(_memory_history)
    fake_count = sum(1 for d in _memory_history if d.get('prediction') == 'Likely Fake')
    real_count = sum(1 for d in _memory_history if d.get('prediction') == 'Likely Real')
    avg_conf = round(sum(d.get('confidence', 0.0) for d in _memory_history) / total_count, 1) if total_count > 0 else 0.0

    high_conf = sum(1 for d in _memory_history if d.get('confidence', 0.0) >= 85.0)
    mid_conf = sum(1 for d in _memory_history if 65.0 <= d.get('confidence', 0.0) < 85.0)
    low_conf = sum(1 for d in _memory_history if d.get('confidence', 0.0) < 65.0)

    recent = [_format_doc(d) for d in _memory_history[:8]]

    real_pct = round((real_count / total_count * 100), 1) if total_count > 0 else 0.0
    fake_pct = round((fake_count / total_count * 100), 1) if total_count > 0 else 0.0

    return {
        'total_analyses': total_count,
        'real_count': real_count,
        'fake_count': fake_count,
        'real_percentage': real_pct,
        'fake_percentage': fake_pct,
        'average_confidence': avg_conf,
        'confidence_distribution': {
            'high (>=85%)': high_conf,
            'medium (65-84%)': mid_conf,
            'low (<65%)': low_conf
        },
        'recent_analyses': recent,
        'database_status': manager.status()
    }
