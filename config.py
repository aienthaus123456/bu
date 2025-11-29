"""Configuration settings for the AI Product Scanner."""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# Database
DATABASE_PATH = BASE_DIR / "data" / "products.db"

# Image storage
IMAGES_DIR = BASE_DIR / "data" / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

# Model settings
MODEL_NAME = "openai/clip-vit-base-patch32"  # CLIP model for image embeddings
EMBEDDING_DIMENSION = 512

# Matching settings
SIMILARITY_THRESHOLD = 0.75  # Minimum similarity score to consider a match
TOP_K_RESULTS = 5  # Number of top matches to return

# Server settings
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 8000))
DEBUG = os.getenv("DEBUG", "true").lower() == "true"

# Ensure data directory exists
(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
