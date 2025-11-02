# utils/gemini_api.py

import google.generativeai as genai
import json
import os
from .config import GEMINI_API_KEY, METADATA_FILE

def get_gemini_prompt_template():
    """ Mengembalikan template prompt dari super-prompt Anda """
    return """
Kamu adalah sistem AI yang mencari momen paling menarik dari video.
Saya akan memberikan transkrip video lengkap dengan timestamp [HH:MM:SS].
Tugasmu adalah mengidentifikasi 3-5 segmen (klip) yang paling berpotensi viral, menarik, atau memiliki "hook" kuat.

Transkrip:
{TRANSCRIPT_INPUT}

Kembalikan hasil HANYA dalam format JSON berikut. Jangan tambahkan penjelasan atau teks lain di luar JSON. Pastikan JSON valid.
Durasi klip idealnya antara 15 detik hingga 60 detik.

{
"clips": [
  {
    "id": 1,
    "start_time": "00:01:10",
    "end_time": "00:01:35",
    "duration": 25,
    "clip_title": "Judul Menarik Untuk Klip Ini",
    "hook": "Kalimat pembuka yang bikin penasaran dari transkrip.",
    "reason": "Mengapa klip ini menarik (misal: mengandung fakta unik, emosi tinggi, lucu, dll.)"
  }
]
}
"""

def analyze_transcript_for_clips(transcript_text):
    """
    Mengirim transkrip ke Gemini API dan mengembalikan hasil analisis JSON.
    """
    if not GEMINI_API_KEY or GEMINI_API_KEY == "GEMINI_API_KEY_BELUM_DISET":
        print("Error: GEMINI_API_KEY tidak valid. Cek file .env")
        return None, "Error: GEMINI_API_KEY tidak valid. Cek file .env"

    try:
        genai.configure(api_key=GEMINI_API_KEY)
        
        # --- INI ADALAH PERBAIKANNYA ---
        # Menggunakan model 'gemini-2.5-flash' sesuai saran Anda
        model = genai.GenerativeModel('gemini-2.5-flash')
        # --- AKHIR PERBAIKAN ---

        prompt_template = get_gemini_prompt_template()
        final_prompt = prompt_template.replace("{TRANSCRIPT_INPUT}", transcript_text)
        
        print("Mengirim transkrip ke Gemini API (model: gemini-2.5-flash)...")
        
        response = model.generate_content(final_prompt)
        
        clean_json_str = response.text.strip().replace("```json", "").replace("```", "")
        
        with open(METADATA_FILE, "w", encoding="utf-8") as f:
            f.write(clean_json_str)

        analysis_result = json.loads(clean_json_str)
        print(f"Analisis Gemini selesai. Hasil tersimpan di {METADATA_FILE}")
        return analysis_result, None

    except json.JSONDecodeError:
        error_msg = f"Error: Gagal mem-parsing JSON dari Gemini. Response mentah: {response.text}"
        print(error_msg)
        return None, error_msg
    except Exception as e:
        error_msg = f"Error saat memanggil Gemini API: {e}"
        print(error_msg)
        if 'response' in locals():
            print(f"Response mentah: {response.text}")
        return None, error_msg