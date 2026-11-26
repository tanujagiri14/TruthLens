# TruthLens — AI-Powered Fake News Detection System

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.14-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1.3-green.svg)](https://flask.palletsprojects.com/)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-1.9.0-orange.svg)](https://scikit-learn.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Active-brightgreen.svg)](https://www.mongodb.com/)
[![License](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)

**TruthLens** is an end-to-end AI-powered news credibility and fake news detection web application. It evaluates news headlines and full articles against linguistic patterns, sensationalist markers, and stylistic signatures using Natural Language Processing (NLP) and supervised Machine Learning classifiers.

---

## 📌 Main Features

1. **Modern Glassmorphic UI:** Clean, responsive dark-themed user interface built with Bootstrap 5, custom CSS tokens, and font typography (Inter & Outfit).
2. **Dual Input Analysis:** Accepts single headlines or full multi-paragraph news articles.
3. **1-Click Preset Samples:** Built-in test samples for instant 1-click evaluation of both Real and Fake news.
4. **Machine Learning Classification:** Trained on 30,000+ balanced news articles, distinguishing between **Likely Real** and **Likely Fake**.
5. **Confidence Percentage Meter:** Provides probabilistic confidence scores ($0\% - 100\%$) and complete probability distributions.
6. **Explainable AI (XAI) & Text Highlights:** Highlights specific words and phrases that influenced the model's prediction with interactive tooltips and influence weights.
7. **Linguistic & Stylometric Signals:** Analyzes uppercase letter ratios, exclamation frequencies, lexical diversity, and emotional trigger keywords.
8. **MongoDB Persistence:** Automatically stores analysis history, verdicts, confidence scores, and timestamps in MongoDB (`truthlens_db`), with seamless fallback cache support.
9. **Analytics Dashboard:** Interactive Chart.js visualizations showing class distributions, confidence intervals, confusion matrix heatmap, and model benchmark comparisons.
10. **Full History Audit Log:** Real-time search, filter by prediction, modal inspector, individual record deletion, and JSON export.
11. **Responsible AI Guidelines:** Prominently presents predictions as statistical estimates rather than verified ground facts.

---

## 🏗️ System Architecture

```
TruthLens/
├── backend/
│   ├── app.py                   # Flask server, route controllers, REST APIs
│   ├── config.py                # Environment configuration & MongoDB settings
│   ├── predictor.py             # Model inference, confidence scoring & XAI highlights
│   └── utils.py                 # Preset sample news articles & helper utilities
├── database/
│   ├── mongo_client.py          # Resilient MongoDB client with auto-reconnect & fallback
│   └── models.py                # CRUD data layer, statistical aggregations & schema logic
├── model_training/
│   ├── preprocess.py            # Text cleaning, watermark stripping, contraction expansion
│   ├── train.py                 # Model training pipeline (TF-IDF + Logistic Regression & PAC)
│   ├── evaluate.py              # CLI evaluation summary and confusion matrix printer
│   └── saved_models/            # Serialized models, vectorizer & metrics.json
│       ├── truthlens_model.joblib
│       ├── truthlens_lr_model.joblib
│       ├── truthlens_pac_model.joblib
│       ├── tfidf_vectorizer.joblib
│       └── model_metrics.json
├── dataset/                     # Excluded from Git (.gitignore); download via Google Drive link below
│   └── True_False/              # True/False dataset (True.csv & Fake.csv)
├── frontend/
│   ├── templates/
│   │   ├── base.html            # Base layout with navbar, DB health badge, footer
│   │   ├── index.html           # Main News Analyzer with live highlighted indicators
│   │   ├── dashboard.html       # Analytics Dashboard, Chart.js graphs, confusion matrix
│   │   ├── history.html         # Audit history table, search, filter, inspection modal
│   │   └── about.html           # Methodology, NLP architecture, and ethics
│   └── static/
│       ├── css/style.css        # Premium dark glassmorphism styling
│       ├── js/app.js            # Frontend logic for Analyzer
│       ├── js/dashboard.js      # Dashboard charts & benchmark visualizer
│       ├── js/history.js        # History logs, modal display, and search
│       └── img/favicon.svg      # SVG brand mark
├── .gitignore                   # Excludes datasets, __pycache__, and local environment files
├── requirements.txt             # Python dependencies
├── run.py                       # Main application launcher
└── README.md                    # Documentation & setup guide
```

---

## 📂 Dataset

TruthLens uses the **True/False dataset** (`True.csv` and `Fake.csv`, based on the ISOT Fake News Dataset). Due to GitHub file size limits, the raw dataset files are excluded from this repository via `.gitignore` and hosted on Google Drive:

- **True/False Dataset (Google Drive):** [Download True/False Dataset](https://drive.google.com/file/d/1Y5t896qukSgvKvns-BhZgcsxLUcm9Lvy/view?usp=sharing)
  - Direct URL: `https://drive.google.com/file/d/1Y5t896qukSgvKvns-BhZgcsxLUcm9Lvy/view?usp=sharing`
- **Local Directory Structure (for retraining):**
  Extract/place `True.csv` and `Fake.csv` into `dataset/True_False/`:
  ```text
  dataset/
  └── True_False/
      ├── True.csv
      └── Fake.csv
  ```

> **Note:** Pre-trained models are already included in `model_training/saved_models/`, so downloading the True/False dataset is only required if you want to inspect the data or retrain the classifiers.

---

## 🔬 Machine Learning & Evaluation Benchmark

The models are trained using a balanced subset of 30,000 articles from the **True/False dataset** (15,000 Real from `True.csv`, 15,000 Fake from `Fake.csv`), evaluated on an independent 20% holdout test set (6,000 samples):

| Model Algorithm | Accuracy | Precision | Recall | F1-Score | Primary Use Case |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Logistic Regression (L2)** | **98.20%** | **98.56%** | **97.83%** | **98.19%** | **Primary Model** (Well-calibrated probabilities) |
| **Passive Aggressive (PAC)** | **99.10%** | **99.26%** | **98.93%** | **99.10%** | Online linear classifier comparison |

### Confusion Matrix (Logistic Regression, 6,000 Test Articles)

| | Predicted Real | Predicted Fake |
| :--- | :---: | :---: |
| **Actual Real** | **2,957** (TN) | 43 (FP) |
| **Actual Fake** | 65 (FN) | **2,935** (TP) |

- **Total Correct Classifications:** 5,892 out of 6,000 (98.20%)
- **Vocabulary Size:** 35,000 unigrams & bigrams ($1, 2$) with sublinear TF scaling.

---

## 🚀 Setup & Installation Guide

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- MongoDB Community Server (running on `mongodb://localhost:27017/`)
  *(Note: If MongoDB is offline, TruthLens automatically falls back to an in-memory cache so the application remains 100% operational).*

### 1. Clone the Repository
```bash
git clone https://github.com/tanujagiri14/TruthLens.git
cd TruthLens
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. (Optional) Re-train the Machine Learning Models
Pre-trained models are already provided in `model_training/saved_models/`. To retrain from scratch:
1. Download the **True/False dataset** from [Google Drive](https://drive.google.com/file/d/1Y5t896qukSgvKvns-BhZgcsxLUcm9Lvy/view?usp=sharing).
2. Place `True.csv` and `Fake.csv` into `dataset/True_False/`.
3. Run the training script:
```bash
python model_training/train.py
```
To print the evaluation report:
```bash
python model_training/evaluate.py
```

### 4. Run the TruthLens Application
```bash
python run.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 🌐 Application Pages

- **`/` (Analyzer):** Main home page. Paste headlines/articles, choose models, view predictions, confidence gauge, and interactive highlighted word indicators.
- **`/dashboard`:** Real-time statistics, Real vs Fake donut chart, confidence tier distribution, confusion matrix visualizer, and top feature indicators.
- **`/history`:** Filterable and searchable MongoDB audit logs. Inspect details in an interactive modal, export JSON, or delete entries.
- **`/about`:** Detailed explanation of NLP preprocessing, TF-IDF mathematics, feature attribution, and responsible AI ethics.

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/analyze` | Classifies text, computes confidence & indicators, saves to MongoDB |
| `GET` | `/api/history` | Fetches history records (`?limit=50&search=...&filter=...`) |
| `GET` | `/api/history/<id>` | Retrieves a specific record by MongoDB ID |
| `DELETE` | `/api/history/<id>` | Deletes a record from MongoDB |
| `POST` | `/api/history/clear`| Clears all stored records |
| `GET` | `/api/stats` | Aggregated dashboard metrics & confidence distributions |
| `GET` | `/api/model-info` | Benchmark evaluation metrics & feature indicators |
| `GET` | `/api/samples` | Preset sample news articles for 1-click testing |
| `GET` | `/api/health` | System health and MongoDB connection status |

---

## ⚖️ Ethical & Responsible AI Statement

> **IMPORTANT:** TruthLens presents predictions as **probabilistic statistical estimates** rather than verified ground truth facts. 
> 
> A machine learning model identifies writing styles, emotional punctuation, and vocabulary distributions that correlate with past datasets. It **does not** fact-check physical events or verify claims against primary sources. 
> 
> Highlighting a word or predicting "Likely Fake" does **not** prove that a statement is factually false. Always verify critical news through authoritative news bureaus, primary documentation, and independent fact-checking organizations.

---

## 📄 License
This project is open-source under the MIT License.
