# utils/subtitle_generator.py

import speech_recognition as sr
from pydub import AudioSegment
from pydub.silence import split_on_silence
import os
import re
# --- TAMBAHKAN BASE_DIR UNTUK MEMPERBAIKI PATH FONT ---
from .audio_tools import extract_audio
from .config import ASSETS_DIR, BASE_DIR
# --- AKHIR TAMBAHAN ---
from moviepy.editor import TextClip
# --- KITA JUGA IMPORT FUNGSI HELPER BARU ---
from .text_style import load_style_template, create_caption_clip, get_absolute_font_path

def format_time_srt(seconds):
    """ Helper untuk format timestamp HH:MM:SS """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds_int = int(seconds % 60)
    return f"{hours:02}:{minutes:02}:{seconds_int:02}"

def srt_time_to_seconds(time_str):
    """ Mengubah timestamp SRT 'HH:MM:SS,ms' atau 'HH:MM:SS' menjadi detik (float) """
    try:
        time_str_cleaned = time_str.replace(',', '.')
        parts = time_str_cleaned.split(':')
        
        if len(parts) == 3: 
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
            return hours * 3600 + minutes * 60 + seconds
    except Exception as e:
        print(f"Format waktu tidak valid: {time_str}. Error: {e}")
        return 0

def parse_srt_to_transcript(srt_file_path):
    """ Membaca file .srt dan mengubahnya jadi string transkrip sederhana """
    transcript = ""
    try:
        with open(srt_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        matches = re.finditer(
            r'\d+\n(\d{2}:\d{2}:\d{2},\d{3}) --> \d{2}:\d{2}:\d{2},\d{3}\n(.*?)\n\n',
            content, re.DOTALL
        )
        for match in matches:
            start_time = match.group(1).split(',')[0] 
            text = match.group(2).replace('\n', ' ').strip()
            transcript += f"[{start_time}] {text}\n"
        
        print("Transkrip berhasil dibuat dari file SRT.")
        return transcript
    except Exception as e:
        print(f"Gagal membaca file SRT: {e}")
        return None

def generate_transcript_from_audio(video_path):
    """
    Membuat transkrip dari audio menggunakan pydub dan SpeechRecognition.
    """
    print("Memulai transkrip dari audio (proses ini mungkin lambat)...")
    audio_path = extract_audio(video_path)
    if not audio_path:
        return "Error: Gagal mengekstrak audio untuk transkrip."

    recognizer = sr.Recognizer()
    try:
        sound = AudioSegment.from_mp3(audio_path)
    except Exception as e:
        print(f"Error membaca file audio: {e}")
        return "Error: Gagal membaca file audio."

    print("Memecah audio berdasarkan jeda...")
    chunks = split_on_silence(
        sound,
        min_silence_len=700,
        silence_thresh=sound.dBFS - 14,
        keep_silence=300
    )
    
    if not chunks:
        print("Tidak ada audio yang terdeteksi.")
        return "Error: Tidak ada audio terdeteksi."

    full_transcript = ""
    current_time_ms = 0
    
    print(f"Mentranskrip {len(chunks)} potongan audio...")
    temp_chunk_dir = os.path.join(ASSETS_DIR, "temp_chunks")
    os.makedirs(temp_chunk_dir, exist_ok=True)

    for i, chunk in enumerate(chunks):
        chunk_path = os.path.join(temp_chunk_dir, f"chunk_{i}.wav")
        chunk.export(chunk_path, format="wav")
        
        if i > 0:
             current_time_ms += len(chunks[i-1]) 
        
        start_time_sec = current_time_ms / 1000.0
        timestamp = format_time_srt(start_time_sec)
        
        try:
            with sr.AudioFile(chunk_path) as source:
                audio_data = recognizer.record(source)
                text = recognizer.recognize_google(audio_data, language="id-ID")
                full_transcript += f"[{timestamp}] {text}\n"
                print(f"[{timestamp}] {text}")
        except sr.UnknownValueError:
            print(f"[{timestamp}] - API tidak mengerti audio")
        except sr.RequestError as e:
            print(f"[{timestamp}] - Error API SpeechRecognition; {e}")
        
        os.remove(chunk_path)

    os.rmdir(temp_chunk_dir)
    print("Transkrip dari audio selesai.")
    return full_transcript

def get_transcript(video_path, srt_path=None):
    """
    Fungsi utama untuk mendapatkan transkrip.
    """
    if srt_path and os.path.exists(srt_path):
        print("Prioritas: Menggunakan file SRT.")
        return parse_srt_to_transcript(srt_path)
    else:
        print("Fallback: Membuat transkrip dari audio (LAMBAT).")
        return generate_transcript_from_audio(video_path)

def create_subtitle_clips_from_srt(srt_file_path, clip_start_time, clip_end_time):
    """
    Membuat daftar klip caption [TextClip, start, duration] dari file SRT.
    """
    style_data = load_style_template()
    style = style_data['caption_style']
    video_width = style_data['video']['resolution'][0]
    
    # --- PERBAIKAN PATH FONT ABSOLUT ---
    font_path = get_absolute_font_path(style_data['font'])
    # --- AKHIR PERBAIKAN ---

    clips_list = []
    
    try:
        with open(srt_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except Exception:
        print(f"Tidak bisa membaca SRT {srt_file_path}, tidak ada caption.")
        return []

    matches = re.finditer(
        r'\d+\n(\d{2}:\d{2}:\d{2},\d{3}) --> \d{2}:\d{2}:\d{2},\d{3}\n(.*?)\n\n',
        content, re.DOTALL
    )
    
    for match in matches:
        start_time_str = match.group(1)
        end_time_str = match.group(2)
        text = match.group(3).replace('\n', ' ').strip()
        
        start_sec = srt_time_to_seconds(start_time_str)
        end_sec = srt_time_to_seconds(end_time_str)

        if start_sec <= clip_end_time and end_sec >= clip_start_time:
            
            true_start = max(start_sec, clip_start_time)
            true_end = min(end_sec, clip_end_time)
            
            relative_start = true_start - clip_start_time
            duration = true_end - true_start
            
            if duration <= 0:
                continue

            caption = create_caption_clip(
                text,
                style['font_size'],
                style['color'],
                font_path, # Kirim path absolut
                video_width
            )
            
            caption = caption.set_position(style['position'], relative=True) \
                             .set_start(relative_start) \
                             .set_duration(duration)
                             
            clips_list.append(caption)
            
    print(f"Membuat {len(clips_list)} klip caption dari SRT.")
    return clips_list