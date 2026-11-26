"""
TruthLens Prediction & Explainability Engine
Loads machine learning models, executes classification, calculates confidence scores,
identifies contributing indicator tokens, and generates explainability highlights.
"""

import os
import re
import json
import joblib
import numpy as np
from datetime import datetime

from model_training.preprocess import clean_text, extract_linguistic_features

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SAVED_MODELS_DIR = os.path.join(BASE_DIR, 'model_training', 'saved_models')


class TruthLensPredictor:
    _instance = None

    def __init__(self):
        self.model = None
        self.pac_model = None
        self.vectorizer = None
        self.metrics = {}
        self.is_loaded = False
        self._load_artifacts()

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load_artifacts(self):
        try:
            model_path = os.path.join(SAVED_MODELS_DIR, 'truthlens_model.joblib')
            pac_path = os.path.join(SAVED_MODELS_DIR, 'truthlens_pac_model.joblib')
            vec_path = os.path.join(SAVED_MODELS_DIR, 'tfidf_vectorizer.joblib')
            metrics_path = os.path.join(SAVED_MODELS_DIR, 'model_metrics.json')

            if os.path.exists(model_path) and os.path.exists(vec_path):
                self.model = joblib.load(model_path)
                self.vectorizer = joblib.load(vec_path)
                if os.path.exists(pac_path):
                    self.pac_model = joblib.load(pac_path)
                if os.path.exists(metrics_path):
                    with open(metrics_path, 'r', encoding='utf-8') as f:
                        self.metrics = json.load(f)
                self.is_loaded = True
                print("[TruthLensPredictor] Models and vectorizer successfully loaded.")
            else:
                print(f"[TruthLensPredictor] Model files not found in {SAVED_MODELS_DIR}.")
                self.is_loaded = False
        except Exception as e:
            print(f"[TruthLensPredictor] Error loading models: {e}")
            self.is_loaded = False

    def validate_input(self, text: str) -> tuple[bool, str]:
        """
        Validates the input text against empty, invalid, or excessive content.
        """
        if not text or not isinstance(text, str):
            return False, "Input cannot be empty. Please enter a headline or article text."

        stripped = text.strip()
        if len(stripped) < 15:
            return False, "Input is too short (minimum 15 characters required for meaningful NLP analysis)."

        words = stripped.split()
        if len(words) < 3:
            return False, "Please provide at least 3 words for accurate linguistic evaluation."

        if len(stripped) > 50000:
            return False, "Input exceeds the maximum limit of 50,000 characters."

        # Check for repetitive single-character or single-word spam
        unique_chars = set(stripped.lower())
        if len(unique_chars) <= 3 and len(stripped) > 20:
            return False, "Input appears to be repetitive gibberish. Please provide coherent news text."

        return True, ""

    def predict(self, text: str, model_type: str = 'logistic_regression') -> dict:
        """
        Executes prediction, confidence scoring, linguistic analysis, and explainability.
        """
        if not self.is_loaded:
            self._load_artifacts()
            if not self.is_loaded:
                return {
                    'success': False,
                    'error': 'Model artifacts are not loaded. Please ensure models are trained.'
                }

        is_valid, err_msg = self.validate_input(text)
        if not is_valid:
            return {'success': False, 'error': err_msg}

        # 1. Linguistic feature extraction on raw text
        ling_features = extract_linguistic_features(text)

        # 2. Text preprocessing for TF-IDF
        cleaned = clean_text(text)
        if not cleaned:
            return {'success': False, 'error': 'After cleaning, no valid textual tokens remained.'}

        # 3. Vectorize text
        tfidf_vec = self.vectorizer.transform([cleaned])

        # 4. Model inference
        selected_model = self.model
        model_name = "Logistic Regression"
        if model_type == 'passive_aggressive' and self.pac_model is not None:
            selected_model = self.pac_model
            model_name = "Passive Aggressive Classifier"

        # Calculate probabilities and prediction
        if hasattr(selected_model, "predict_proba"):
            probs = selected_model.predict_proba(tfidf_vec)[0]
            real_prob = float(probs[0])
            fake_prob = float(probs[1])
        else:
            # For linear classifiers without predict_proba, compute decision margin sigmoid
            decision = selected_model.decision_function(tfidf_vec)[0]
            fake_prob = float(1 / (1 + np.exp(-decision)))
            real_prob = 1.0 - fake_prob

        # Class 1 = Fake, Class 0 = Real
        if fake_prob >= 0.50:
            prediction_label = "Likely Fake"
            label_code = 1
            confidence_pct = round(fake_prob * 100, 1)
            primary_reason = "Model detected linguistic patterns frequently associated with sensational, hyperbolic, or unverified writing styles."
        else:
            prediction_label = "Likely Real"
            label_code = 0
            confidence_pct = round(real_prob * 100, 1)
            primary_reason = "Model detected linguistic patterns characteristic of standard journalistic reporting and neutral attribution."

        # 5. Extract Feature Indicator Words & Highlights
        feature_indicators, highlighted_html = self._explain_prediction(text, cleaned, tfidf_vec)

        # 6. Generate Contextual Explanation Summary
        explanation_details = self._build_explanation(
            prediction_label,
            confidence_pct,
            ling_features,
            feature_indicators
        )

        return {
            'success': True,
            'prediction': prediction_label,
            'label_code': label_code,
            'confidence': confidence_pct,
            'probabilities': {
                'real': round(real_prob * 100, 1),
                'fake': round(fake_prob * 100, 1)
            },
            'model_used': model_name,
            'primary_reason': primary_reason,
            'explanation': explanation_details,
            'linguistic_features': ling_features,
            'top_indicators': feature_indicators,
            'highlighted_text': highlighted_html,
            'analyzed_at': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC'),
            'disclaimer': (
                "TruthLens evaluates linguistic patterns, writing styles, and lexical markers. "
                "It does not perform real-time factual verification against primary ground truth sources. "
                "Predictions are probabilistic statistical estimates and should not be treated as definitive proof of truth or falsehood."
            )
        }

    def _explain_prediction(self, raw_text: str, cleaned_text: str, tfidf_vec) -> tuple[list, str]:
        """
        Computes token-level contribution weights using logistic regression coefficients
        and generates an HTML-highlighted version of the text.
        """
        indicators = []
        if not hasattr(self.model, 'coef_'):
            return indicators, raw_text

        feature_names = self.vectorizer.get_feature_names_out()
        coefs = self.model.coef_[0]

        # Get non-zero indices for this text
        cx = tfidf_vec.tocoo()
        contributions = []

        for idx, val in zip(cx.col, cx.data):
            term = feature_names[idx]
            weight = val * coefs[idx]
            contributions.append({
                'term': term,
                'weight': float(weight),
                'raw_coef': float(coefs[idx]),
                'type': 'fake' if weight > 0 else 'real'
            })

        # Sort by absolute contribution weight
        contributions.sort(key=lambda x: abs(x['weight']), reverse=True)

        top_fake = [c for c in contributions if c['type'] == 'fake'][:8]
        top_real = [c for c in contributions if c['type'] == 'real'][:8]

        # Combine top indicators
        combined_indicators = top_fake[:5] + top_real[:5]
        combined_indicators.sort(key=lambda x: abs(x['weight']), reverse=True)

        # Build highlighted HTML
        # Highlighting terms in the raw text
        highlighted_html = raw_text

        # Escape HTML special chars first
        highlighted_html = (
            highlighted_html
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
        )

        terms_to_highlight = []
        for c in top_fake[:6]:
            terms_to_highlight.append((c['term'], 'fake', round(c['weight'], 2)))
        for c in top_real[:6]:
            terms_to_highlight.append((c['term'], 'real', round(abs(c['weight']), 2)))

        # Sort longer phrases first to prevent sub-string collision
        terms_to_highlight.sort(key=lambda x: len(x[0]), reverse=True)

        for term, term_type, weight in terms_to_highlight:
            # Word boundary regex matching, case-insensitive
            pattern = re.compile(r'\b(' + re.escape(term) + r')\b', re.IGNORECASE)
            badge_class = "tl-mark-fake" if term_type == "fake" else "tl-mark-real"
            tooltip_title = f"{'Sensational / Fake Indicator' if term_type == 'fake' else 'Journalistic / Real Indicator'} (influence: {weight})"

            replacement = (
                f'<mark class="tl-highlight {badge_class}" '
                f'data-bs-toggle="tooltip" title="{tooltip_title}">\\1</mark>'
            )
            highlighted_html = pattern.sub(replacement, highlighted_html)

        return combined_indicators, highlighted_html

    def _build_explanation(self, prediction: str, confidence: float, ling: dict, indicators: list) -> dict:
        """
        Builds a human-readable structured explanation of the classification.
        """
        fake_terms = [i['term'] for i in indicators if i['type'] == 'fake']
        real_terms = [i['term'] for i in indicators if i['type'] == 'real']

        observations = []

        if ling['uppercase_ratio'] > 8.0:
            observations.append(f"Elevated uppercase letter ratio ({ling['uppercase_ratio']}%), often indicative of sensational or emphatic headlines.")

        if ling['exclamation_count'] > 1:
            observations.append(f"Contains {ling['exclamation_count']} exclamation marks, common in emotive or tabloid-style commentary.")

        if ling['sensational_keywords_found']:
            keywords_str = ", ".join(f"'{k}'" for k in ling['sensational_keywords_found'][:4])
            observations.append(f"High-frequency emotional triggers detected: {keywords_str}.")

        if real_terms:
            terms_str = ", ".join(f"'{t}'" for t in real_terms[:4])
            observations.append(f"Presence of standard journalistic phrasing: {terms_str}.")

        if fake_terms:
            terms_str = ", ".join(f"'{t}'" for t in fake_terms[:4])
            observations.append(f"Tokens aligning with stylistic markers in misleading dataset examples: {terms_str}.")

        if not observations:
            observations.append("Text structure and vocabulary exhibited balanced sentence composition and standard length.")

        return {
            'verdict_summary': f"Classified as {prediction} with {confidence}% confidence.",
            'observations': observations,
            'fake_indicator_count': len(fake_terms),
            'real_indicator_count': len(real_terms)
        }


def get_predictor():
    return TruthLensPredictor.get_instance()
