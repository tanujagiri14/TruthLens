"""
TruthLens Model Evaluation Utility
Loads trained artifacts and prints comprehensive evaluation reports.
"""

import os
import json
import joblib
import numpy as np


def print_evaluation_summary():
    metrics_path = os.path.join(os.path.dirname(__file__), 'saved_models', 'model_metrics.json')
    if not os.path.exists(metrics_path):
        print(f"[!] No metrics file found at {metrics_path}. Please run train.py first.")
        return

    with open(metrics_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print("\n" + "=" * 60)
    print("TRUTHLENS AI MODEL EVALUATION REPORT")
    print("=" * 60)
    print(f"Trained At: {data.get('trained_at')}")
    print(f"Dataset Size: {data.get('dataset_size')} samples ({data.get('train_samples')} train, {data.get('test_samples')} test)")
    print(f"TF-IDF Vocabulary: {data.get('vocabulary_size')} features")
    print(f"Training Duration: {data.get('training_duration_seconds')}s")

    for model_key, model_info in data.get('models', {}).items():
        print("\n" + "-" * 40)
        print(f"Model: {model_info['name']}")
        print("-" * 40)
        print(f"  • Accuracy:  {model_info['accuracy'] * 100:.2f}%")
        print(f"  • Precision: {model_info['precision'] * 100:.2f}%")
        print(f"  • Recall:    {model_info['recall'] * 100:.2f}%")
        print(f"  • F1-Score:  {model_info['f1_score'] * 100:.2f}%")

        cm = model_info['confusion_matrix']
        print("\n  Confusion Matrix Breakdown:")
        print(f"    - True Negatives (Correctly Real): {cm['true_negative']}")
        print(f"    - False Positives (Real flagged Fake): {cm['false_positive']}")
        print(f"    - False Negatives (Fake flagged Real): {cm['false_negative']}")
        print(f"    - True Positives (Correctly Fake): {cm['true_positive']}")

    print("\n" + "=" * 60)
    print("Top Indicative Fake News Features:")
    for item in data.get('top_fake_indicators', [])[:10]:
        print(f"  [FAKE]  {item['term']:<25} (weight: +{item['weight']})")

    print("\nTop Indicative Real News Features:")
    for item in data.get('top_real_indicators', [])[:10]:
        print(f"  [REAL]  {item['term']:<25} (weight: -{item['weight']})")
    print("=" * 60 + "\n")


if __name__ == '__main__':
    print_evaluation_summary()
