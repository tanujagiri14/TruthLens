"""
TruthLens Text Preprocessing Module
Provides NLP text cleaning, normalization, and linguistic feature extraction.
"""

import re
import string

# Curated English stop words list (independent of external network downloads)
STOP_WORDS = {
    'a', 'about', 'above', 'after', 'again', 'against', 'all', 'am', 'an', 'and', 'any',
    'are', 'aren', "aren't", 'as', 'at', 'be', 'because', 'been', 'before', 'being', 'below',
    'between', 'both', 'but', 'by', 'can', 'could', 'couldn', "couldn't", 'd', 'did', 'didn',
    "didn't", 'do', 'does', 'doesn', "doesn't", 'doing', 'don', "don't", 'down', 'during',
    'each', 'few', 'for', 'from', 'further', 'had', 'hadn', "hadn't", 'has', 'hasn', "hasn't",
    'have', 'haven', "haven't", 'having', 'he', 'hed', 'hell', 'hes', 'her', 'here', 'heres',
    'hers', 'herself', 'him', 'himself', 'his', 'how', 'hows', 'i', 'id', 'ill', 'im', 'ive',
    'if', 'in', 'into', 'is', 'isn', "isn't", 'it', 'its', 'itself', 'just', 'll', 'm', 'ma',
    'me', 'mightn', "mightn't", 'more', 'most', 'mustn', "mustn't", 'my', 'myself', 'needn',
    "needn't", 'no', 'nor', 'not', 'now', 'o', 'of', 'off', 'on', 'once', 'only', 'or', 'other',
    'our', 'ours', 'ourselves', 'out', 'over', 'own', 're', 's', 'same', 'shan', "shan't", 'she',
    'shed', 'shell', 'shes', 'should', "should've", 'shouldn', "shouldn't", 'so', 'some', 'such',
    't', 'than', 'that', "that'll", 'thats', 'the', 'their', 'theirs', 'them', 'themselves',
    'then', 'there', 'theres', 'these', 'they', 'theyd', 'theyll', 'theyre', 'theyve', 'this',
    'those', 'through', 'to', 'too', 'under', 'until', 'up', 've', 'very', 'was', 'wasn', "wasn't",
    'we', 'wed', 'well', 'were', "weren't", 'weve', 'what', 'whats', 'when', 'whens', 'where',
    'wheres', 'which', 'while', 'who', 'whos', 'whom', 'why', 'whys', 'with', 'won', "won't",
    'would', 'wouldn', "wouldn't", 'y', 'you', 'youd', 'youll', 'youre', 'youve', 'your',
    'yours', 'yourself', 'yourselves'
}

CONTRACTIONS = {
    r"won\'t": "will not",
    r"can\'t": "cannot",
    r"n\'t": " not",
    r"\'re": " are",
    r"\'s": " is",
    r"\'d": " would",
    r"\'ll": " will",
    r"\'t": " not",
    r"\'ve": " have",
    r"\'m": " am",
}


def clean_text(raw_text: str, remove_stopwords: bool = False) -> str:
    """
    Cleans and normalizes news text:
    - Strips source leaks and publisher watermarks
    - Strips URLs, HTML tags, and email addresses
    - Normalizes quotes, dashes, and contractions
    - Keeps alphanumeric tokens and clean spaces
    """
    if not isinstance(raw_text, str):
        return ""

    text = raw_text

    # Strip Reuters / News agency header pattern (e.g., "WASHINGTON (Reuters) - ")
    text = re.sub(r'^[A-Za-z\s,]+(?:\(Reuters\)|Reuters)?\s*[-—]\s*', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'\(Reuters\)', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'\bReuters\b', ' ', text, flags=re.IGNORECASE)

    # Strip common photo / attribution credits that can introduce dataset bias
    text = re.sub(r'(?:featured\s+)?image\s+via\s+[^\n\.]+', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'photo\s+by\s+[^\n\.]+', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'getty\s+images', ' ', text, flags=re.IGNORECASE)

    # Remove URLs
    text = re.sub(r'https?://\S+|www\.\S+', ' ', text)

    # Remove HTML tags
    text = re.sub(r'<.*?>', ' ', text)

    # Remove email addresses
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b', ' ', text)

    # Remove Twitter handles
    text = re.sub(r'@\w+', ' ', text)

    # Standardize curly quotes and apostrophes
    text = text.replace('‘', "'").replace('’', "'").replace('“', '"').replace('”', '"')

    # Expand common contractions
    for pattern, replacement in CONTRACTIONS.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    # Remove non-alphabet characters (keep numbers and words, replace symbols with space)
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)

    # Lowercase
    text = text.lower()

    # Normalize whitespace
    tokens = text.split()

    if remove_stopwords:
        tokens = [t for t in tokens if t not in STOP_WORDS and len(t) > 1]

    return " ".join(tokens)


def extract_linguistic_features(raw_text: str) -> dict:
    """
    Extracts stylometric and linguistic statistics from the raw input:
    - Uppercase ratio (indicates shouting / sensationalism)
    - Exclamation and question mark frequencies
    - Word count, character count, sentence count
    - Average word length
    - Lexical diversity (unique words / total words)
    - Sensational words count
    """
    if not isinstance(raw_text, str) or not raw_text.strip():
        return {
            'word_count': 0,
            'char_count': 0,
            'sentence_count': 0,
            'uppercase_ratio': 0.0,
            'exclamation_count': 0,
            'question_count': 0,
            'lexical_diversity': 0.0,
            'avg_word_length': 0.0,
            'sensational_keywords_found': []
        }

    char_count = len(raw_text)
    words = re.findall(r'\b\w+\b', raw_text)
    word_count = len(words)

    # Sentence count
    sentences = [s for s in re.split(r'[.!?]+', raw_text) if s.strip()]
    sentence_count = max(1, len(sentences))

    # Uppercase letters count vs alphabetic characters
    alpha_chars = [c for c in raw_text if c.isalpha()]
    upper_chars = [c for c in alpha_chars if c.isupper()]
    uppercase_ratio = round((len(upper_chars) / len(alpha_chars)) * 100, 2) if alpha_chars else 0.0

    exclamation_count = raw_text.count('!')
    question_count = raw_text.count('?')

    # Lexical diversity
    lower_words = [w.lower() for w in words]
    unique_words = set(lower_words)
    lexical_diversity = round((len(unique_words) / word_count) * 100, 2) if word_count > 0 else 0.0

    avg_word_length = round(sum(len(w) for w in words) / word_count, 2) if word_count > 0 else 0.0

    # Common sensational / clickbait triggers to monitor
    sensational_bank = {
        'shocking', 'unbelievable', 'mindblowing', 'bombshell', 'secret',
        'exposed', 'miracle', 'conspiracy', 'coverup', 'must-see', 'urgent',
        'destroy', 'shreds', 'panic', 'hoax', 'bizarre', 'scandal', 'banned',
        'outrageous', 'forbidden', 'hidden truth', 'they don\'t want you to know'
    }

    raw_lower = raw_text.lower()
    found_sensational = [term for term in sensational_bank if term in raw_lower]

    return {
        'word_count': word_count,
        'char_count': char_count,
        'sentence_count': sentence_count,
        'uppercase_ratio': uppercase_ratio,
        'exclamation_count': exclamation_count,
        'question_count': question_count,
        'lexical_diversity': lexical_diversity,
        'avg_word_length': avg_word_length,
        'sensational_keywords_found': found_sensational
    }
