"""
TruthLens Application Entrypoint
Run this file with: python run.py
"""

import os
import sys

# Ensure root folder is on Python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from backend.app import app

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    print("\n" + "=" * 55)
    print("  TRUTHLENS — AI FAKE NEWS DETECTION SYSTEM")
    print("=" * 55)
    print(f"  Access web application: http://127.0.0.1:{port}")
    print(f"  API Documentation:      http://127.0.0.1:{port}/api/health")
    print("=" * 55 + "\n")
    app.run(host='0.0.0.0', port=port, debug=True)
