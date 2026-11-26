"""
TruthLens — Flask Web Application Backend
Serves HTML templates and REST APIs for news analysis, MongoDB history, and dashboard analytics.
"""

import os
import sys
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

# Ensure root directory is on Python path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.config import Config
from backend.predictor import get_predictor
from backend.utils import get_preset_samples
from database.mongo_client import MongoConnectionManager
from database.models import (
    save_analysis, get_history, get_analysis_by_id,
    delete_analysis, clear_all_history, get_dashboard_stats
)

template_dir = os.path.join(BASE_DIR, 'frontend', 'templates')
static_dir = os.path.join(BASE_DIR, 'frontend', 'static')

app = Flask(
    __name__,
    template_folder=template_dir,
    static_folder=static_dir,
    static_url_path='/static'
)
app.config.from_object(Config)
CORS(app)

predictor = get_predictor()


# ==========================================
# Frontend Page Routes
# ==========================================

@app.route('/')
def index_page():
    """Home / News Analyzer Page"""
    return render_template('index.html', active_page='home')


@app.route('/dashboard')
def dashboard_page():
    """Analytics & Model Performance Dashboard"""
    return render_template('dashboard.html', active_page='dashboard')


@app.route('/history')
def history_page():
    """Previous Analysis History Logs"""
    return render_template('history.html', active_page='history')


@app.route('/about')
def about_page():
    """System Architecture, NLP Methodology & Ethics"""
    return render_template('about.html', active_page='about')


# ==========================================
# REST API Endpoints
# ==========================================

@app.route('/api/analyze', methods=['POST'])
def api_analyze_news():
    """
    Submits news text for prediction, confidence scoring, indicator highlighting,
    and stores the record in MongoDB.
    """
    data = request.get_json(silent=True) or {}
    text = data.get('text', '')
    model_type = data.get('model_type', 'logistic_regression')

    # Run Prediction & Explainability
    result = predictor.predict(text, model_type=model_type)

    if not result.get('success'):
        return jsonify(result), 400

    # Save to MongoDB
    record_to_save = {
        'text_snippet': text[:280] + ('...' if len(text) > 280 else ''),
        'full_text': text,
        'prediction': result['prediction'],
        'label_code': result['label_code'],
        'confidence': result['confidence'],
        'probabilities': result['probabilities'],
        'linguistic_features': result['linguistic_features'],
        'top_indicators': result['top_indicators'],
        'model_used': result['model_used']
    }

    try:
        saved_record = save_analysis(record_to_save)
        result['saved_id'] = saved_record.get('id')
        result['timestamp_formatted'] = saved_record.get('timestamp_formatted')
    except Exception as e:
        result['db_warning'] = f"Database save warning: {str(e)}"

    return jsonify(result), 200


@app.route('/api/history', methods=['GET'])
def api_get_history():
    """
    Retrieves stored analysis records from MongoDB with pagination, search, and filtering.
    """
    limit = min(int(request.args.get('limit', 50)), 100)
    skip = int(request.args.get('skip', 0))
    search = request.args.get('search', '').strip()
    filter_label = request.args.get('filter', '').strip()

    records = get_history(
        limit=limit,
        skip=skip,
        search_query=search if search else None,
        filter_label=filter_label if filter_label else None
    )
    return jsonify({
        'success': True,
        'count': len(records),
        'records': records
    })


@app.route('/api/history/<item_id>', methods=['GET'])
def api_get_history_item(item_id):
    """Retrieves a single historical analysis record by ID."""
    record = get_analysis_by_id(item_id)
    if not record:
        return jsonify({'success': False, 'error': 'Record not found'}), 404
    return jsonify({'success': True, 'record': record})


@app.route('/api/history/<item_id>', methods=['DELETE'])
def api_delete_history_item(item_id):
    """Deletes an analysis record from MongoDB."""
    deleted = delete_analysis(item_id)
    if not deleted:
        return jsonify({'success': False, 'error': 'Record could not be deleted or not found'}), 404
    return jsonify({'success': True, 'message': 'Record deleted successfully'})


@app.route('/api/history/clear', methods=['POST', 'DELETE'])
def api_clear_history():
    """Clears all historical analyses."""
    count = clear_all_history()
    return jsonify({
        'success': True,
        'message': f'Successfully cleared {count} records from analysis history.',
        'deleted_count': count
    })


@app.route('/api/stats', methods=['GET'])
def api_get_stats():
    """Returns aggregated dashboard statistics."""
    stats = get_dashboard_stats()
    return jsonify({'success': True, 'stats': stats})


@app.route('/api/model-info', methods=['GET'])
def api_get_model_info():
    """Returns trained model performance metrics, confusion matrices, and feature lists."""
    metrics = predictor.metrics
    return jsonify({
        'success': True,
        'is_loaded': predictor.is_loaded,
        'metrics': metrics
    })


@app.route('/api/samples', methods=['GET'])
def api_get_samples():
    """Returns preset example news articles for 1-click user testing."""
    return jsonify({
        'success': True,
        'samples': get_preset_samples()
    })


@app.route('/api/health', methods=['GET'])
def api_health():
    """System health status."""
    db_status = MongoConnectionManager.get_instance().status()
    return jsonify({
        'status': 'healthy',
        'model_loaded': predictor.is_loaded,
        'database': db_status
    })


# ==========================================
# Error Handlers
# ==========================================

@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith('/api/'):
        return jsonify({'success': False, 'error': 'Endpoint not found'}), 404
    return render_template('index.html', active_page='home'), 404


@app.errorhandler(500)
def internal_error(error):
    if request.path.startswith('/api/'):
        return jsonify({'success': False, 'error': 'Internal server error'}), 500
    return render_template('index.html', active_page='home'), 500


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    print(f"\n==================================================")
    print(f"TruthLens Server starting at: http://127.0.0.1:{port}")
    print(f"==================================================\n")
    app.run(host='0.0.0.0', port=port, debug=True)
