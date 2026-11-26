"""
TruthLens Model Training Pipeline
Trains TF-IDF text classification models (Logistic Regression & Passive Aggressive Classifier),
evaluates metrics (Accuracy, Precision, Recall, F1, Confusion Matrix),
extracts top feature indicator weights, and saves joblib artifacts and metrics.json.
"""

import os
import sys
import time
import json
import joblib
import numpy as np
import pandas as pd
from datetime import datetime

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, PassiveAggressiveClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from model_training.preprocess import clean_text


def load_dataset(sample_size_per_class: int = 15000):
    """
    Loads and balances articles from available datasets (True_False / WELFake).
    Label 0 = Real / Reliable, Label 1 = Fake / Unreliable
    """
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    true_csv = os.path.join(base_dir, 'dataset', 'True_False', 'True.csv')
    fake_csv = os.path.join(base_dir, 'dataset', 'True_False', 'Fake.csv')
    welfake_csv = os.path.join(base_dir, 'dataset', 'WELFake_Dataset.csv', 'WELFake_Dataset.csv')

    data_frames = []

    if os.path.exists(true_csv) and os.path.exists(fake_csv):
        print(f"[*] Loading ISOT True/False dataset from: {true_csv} and {fake_csv}")
        df_fake = pd.read_csv(fake_csv, nrows=sample_size_per_class)
        df_true = pd.read_csv(true_csv, nrows=sample_size_per_class)

        df_fake['label'] = 1  # Fake
        df_true['label'] = 0  # Real

        # Combine title and text
        df_fake['raw_content'] = df_fake['title'].fillna('') + ' ' + df_fake['text'].fillna('')
        df_true['raw_content'] = df_true['title'].fillna('') + ' ' + df_true['text'].fillna('')

        data_frames.extend([df_fake[['raw_content', 'label']], df_true[['raw_content', 'label']]])

    elif os.path.exists(welfake_csv):
        print(f"[*] Loading WELFake dataset from: {welfake_csv}")
        df_wel = pd.read_csv(welfake_csv)
        df_wel = df_wel.dropna(subset=['title', 'text'], how='all')
        df_wel['raw_content'] = df_wel['title'].fillna('') + ' ' + df_wel['text'].fillna('')
        # sample equally
        fake_sub = df_wel[df_wel['label'] == 1].head(sample_size_per_class)
        true_sub = df_wel[df_wel['label'] == 0].head(sample_size_per_class)
        data_frames.extend([fake_sub[['raw_content', 'label']], true_sub[['raw_content', 'label']]])
    else:
        raise FileNotFoundError("Could not locate True/False or WELFake dataset in dataset directory.")

    df = pd.concat(data_frames, ignore_index=True)
    df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    print(f"[*] Total dataset size: {len(df)} (Fake: {(df['label'] == 1).sum()}, Real: {(df['label'] == 0).sum()})")
    return df


def train_models():
    """
    Main training function:
    1. Preprocesses text
    2. Fits TF-IDF Vectorizer
    3. Trains Logistic Regression & Passive Aggressive Classifier
    4. Evaluates both models
    5. Saves models and metadata to model_training/saved_models/
    """
    start_time = time.time()
    save_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'saved_models'))
    os.makedirs(save_dir, exist_ok=True)

    print("==================================================")
    print("TruthLens — AI Model Training & Evaluation")
    print("==================================================")

    # 1. Load Data
    df = load_dataset(sample_size_per_class=15000)

    # 2. Preprocess Text
    print("[*] Preprocessing text with NLP normalization...")
    df['clean_text'] = df['raw_content'].apply(clean_text)
    # Filter out empty or ultra short rows
    df = df[df['clean_text'].str.split().str.len() >= 5].reset_index(drop=True)
    print(f"[*] Valid samples after cleaning: {len(df)}")

    # 3. Train-Test Split (80% train, 20% test stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        df['clean_text'],
        df['label'],
        test_size=0.2,
        random_state=42,
        stratify=df['label']
    )
    print(f"[*] Training set: {len(X_train)} samples, Test set: {len(X_test)} samples")

    # 4. TF-IDF Feature Extraction
    print("[*] Fitting TfidfVectorizer (unigrams + bigrams, max_features=35000)...")
    tfidf = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=35000,
        sublinear_tf=True,
        min_df=3,
        stop_words='english'
    )
    X_train_vec = tfidf.fit_transform(X_train)
    X_test_vec = tfidf.transform(X_test)
    print(f"[*] TF-IDF matrix shape: {X_train_vec.shape}")

    # 5. Train Logistic Regression Model
    print("[*] Training Logistic Regression classifier (C=2.5, solver='lbfgs')...")
    lr_model = LogisticRegression(C=2.5, max_iter=1000, solver='lbfgs', random_state=42)
    lr_model.fit(X_train_vec, y_train)

    lr_preds = lr_model.predict(X_test_vec)
    lr_probs = lr_model.predict_proba(X_test_vec)[:, 1]

    lr_acc = float(accuracy_score(y_test, lr_preds))
    lr_prec = float(precision_score(y_test, lr_preds))
    lr_rec = float(recall_score(y_test, lr_preds))
    lr_f1 = float(f1_score(y_test, lr_preds))
    lr_cm = confusion_matrix(y_test, lr_preds).tolist()

    print(f"    Logistic Regression -> Accuracy: {lr_acc:.4f}, Precision: {lr_prec:.4f}, Recall: {lr_rec:.4f}, F1: {lr_f1:.4f}")

    # 6. Train Passive Aggressive Classifier with probability calibration
    print("[*] Training Passive Aggressive Classifier (C=0.5)...")
    pac_base = PassiveAggressiveClassifier(C=0.5, max_iter=1000, random_state=42)
    pac_base.fit(X_train_vec, y_train)
    pac_preds = pac_base.predict(X_test_vec)

    pac_acc = float(accuracy_score(y_test, pac_preds))
    pac_prec = float(precision_score(y_test, pac_preds))
    pac_rec = float(recall_score(y_test, pac_preds))
    pac_f1 = float(f1_score(y_test, pac_preds))
    pac_cm = confusion_matrix(y_test, pac_preds).tolist()

    print(f"    Passive Aggressive  -> Accuracy: {pac_acc:.4f}, Precision: {pac_prec:.4f}, Recall: {pac_rec:.4f}, F1: {pac_f1:.4f}")

    # 7. Extract Feature Indicator Words/Phrases
    feature_names = np.array(tfidf.get_feature_names_out())
    coefs = lr_model.coef_[0]

    # Highest positive coefficients indicate fake news markers
    top_fake_indices = coefs.argsort()[-40:][::-1]
    top_fake_features = [{'term': str(feature_names[i]), 'weight': round(float(coefs[i]), 4)} for i in top_fake_indices]

    # Lowest (most negative) coefficients indicate real news markers
    top_real_indices = coefs.argsort()[:40]
    top_real_features = [{'term': str(feature_names[i]), 'weight': round(float(abs(coefs[i])), 4)} for i in top_real_indices]

    # 8. Save Artifacts
    print(f"[*] Saving serialized models to: {save_dir}")
    lr_path = os.path.join(save_dir, 'truthlens_lr_model.joblib')
    pac_path = os.path.join(save_dir, 'truthlens_pac_model.joblib')
    vec_path = os.path.join(save_dir, 'tfidf_vectorizer.joblib')
    primary_path = os.path.join(save_dir, 'truthlens_model.joblib')

    joblib.dump(lr_model, lr_path, compress=3)
    joblib.dump(pac_base, pac_path, compress=3)
    joblib.dump(tfidf, vec_path, compress=3)
    # Save primary model as Logistic Regression for direct confidence scoring
    joblib.dump(lr_model, primary_path, compress=3)

    # 9. Save Detailed Evaluation Metrics JSON
    metrics_data = {
        'trained_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC'),
        'training_duration_seconds': round(time.time() - start_time, 2),
        'dataset_size': len(df),
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'vocabulary_size': len(tfidf.vocabulary_),
        'primary_model': 'Logistic Regression',
        'models': {
            'logistic_regression': {
                'name': 'Logistic Regression (L2 Regularized)',
                'accuracy': round(lr_acc, 4),
                'precision': round(lr_prec, 4),
                'recall': round(lr_rec, 4),
                'f1_score': round(lr_f1, 4),
                'confusion_matrix': {
                    'true_negative': lr_cm[0][0],  # Real correctly classified as Real
                    'false_positive': lr_cm[0][1], # Real incorrectly classified as Fake
                    'false_negative': lr_cm[1][0], # Fake incorrectly classified as Real
                    'true_positive': lr_cm[1][1]   # Fake correctly classified as Fake
                },
                'matrix_raw': lr_cm
            },
            'passive_aggressive': {
                'name': 'Passive Aggressive Classifier',
                'accuracy': round(pac_acc, 4),
                'precision': round(pac_prec, 4),
                'recall': round(pac_rec, 4),
                'f1_score': round(pac_f1, 4),
                'confusion_matrix': {
                    'true_negative': pac_cm[0][0],
                    'false_positive': pac_cm[0][1],
                    'false_negative': pac_cm[1][0],
                    'true_positive': pac_cm[1][1]
                },
                'matrix_raw': pac_cm
            }
        },
        'top_fake_indicators': top_fake_features,
        'top_real_indicators': top_real_features
    }

    metrics_path = os.path.join(save_dir, 'model_metrics.json')
    with open(metrics_path, 'w', encoding='utf-8') as f:
        json.dump(metrics_data, f, indent=2)

    print(f"[*] Metrics report saved to: {metrics_path}")
    print(f"[OK] Training completed successfully in {time.time() - start_time:.2f} seconds!")
    return metrics_data


if __name__ == '__main__':
    train_models()
