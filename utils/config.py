# utils/config.py

import os
from dotenv import load_dotenv

# Muat variabel dari file .env 
load_dotenv()

# Ambil API key dari environment variable
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    print("PERINGATAN: GEMINI_API_KEY tidak ditemukan. Buat file .env")
    GEMINI_API_KEY = "GEMINI_API_KEY_BELUM_DISET"

# Folder default
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIPS_DIR = os.path.join(BASE_DIR, "clips")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BACKSOUND_DIR = os.path.join(ASSETS_DIR, "backsound")
TEMPLATE_FILE = os.path.join(BASE_DIR, "templates", "default_style.json")
METADATA_FILE = os.path.join(BASE_DIR, "clips_metadata.json")

# Pastikan folder ada
os.makedirs(CLIPS_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(BACKSOUND_DIR, exist_ok=True)