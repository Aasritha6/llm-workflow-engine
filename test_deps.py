#!/usr/bin/env python3
"""Quick test to verify the project can import everything."""
import sys
print(f"Python version: {sys.version}")

try:
    import pydantic
    print(f"Pydantic: {pydantic.__version__}")
except ImportError as e:
    print(f"Pydantic: FAILED - {e}")

try:
    import fastapi
    print(f"FastAPI: {fastapi.__version__}")
except ImportError as e:
    print(f"FastAPI: FAILED - {e}")

try:
    import uvicorn
    print("Uvicorn: OK")
except ImportError as e:
    print(f"Uvicorn: FAILED - {e}")

try:
    import faiss
    print("FAISS: OK")
except ImportError as e:
    print(f"FAISS: FAILED - {e}")

try:
    import sentence_transformers
    print("Sentence Transformers: OK")
except ImportError as e:
    print(f"Sentence Transformers: FAILED - {e}")

try:
    import sqlalchemy
    print(f"SQLAlchemy: {sqlalchemy.__version__}")
except ImportError as e:
    print(f"SQLAlchemy: FAILED - {e}")

try:
    import psutil
    print("psutil: OK")
except ImportError as e:
    print(f"psutil: FAILED - {e}")

try:
    import numpy
    print("NumPy: OK")
except ImportError as e:
    print(f"NumPy: FAILED - {e}")

try:
    import pandas
    print("Pandas: OK")
except ImportError as e:
    print(f"Pandas: FAILED - {e}")

print("\nAll core dependencies checked!")
print("\nTo run the project:")
print("  python main.py --demo    # Run demo")
print("  python main.py --api     # Start API server")
