# utils/video_tools.py

import yt_dlp
import os
import ffmpeg
import json
import time
from moviepy.editor import *
from .config import ASSETS_DIR, CLIPS_DIR, METADATA_FILE
from .text_style import create_header_clip, load_style_template
from .audio_tools import mix_audio_with_backsound
from .subtitle_generator import create_subtitle_clips_from_srt, srt_time_to_seconds

# --- Import PIL dan Numpy DIHAPUS ---

def print_download_progress(d):
    """ Hook untuk menampilkan progress download yt_dlp """
    if d['status'] == 'downloading':
        percent = d.get('_percent_str', '0.0%').strip()
        speed = d.get('_speed_str', 'N/A').strip()
        eta = d.get('_eta_str', 'N/A').strip()
        print(f'\rDownloading... {percent} | {speed} | ETA {eta}', end='')
    elif d['status'] == 'finished':
        print(f"\nDownload selesai: {d['filename']}")

def download_video_and_subs(url):
    """
    Mengunduh video 720p dan subtitle (jika ada) dari YouTube.
    """
    
    video_output_base = os.path.join(ASSETS_DIR, 'source_video')
    video_output_final = video_output_base + '.mp4'
    
    if os.path.exists(video_output_final): 
        os.remove(video_output_final)
    for f in os.listdir(ASSETS_DIR):
        if f.startswith('source_video') and (f.endswith('.srt') or f.endswith('.mp4') or f.endswith('.webm') or f.endswith('.m4a')):
            os.remove(os.path.join(ASSETS_DIR, f))

    ydl_opts = {
        'format': 'bestvideo[height<=720]+bestaudio/best[height<=720]',
        'outtmpl': video_output_base, 
        'merge_output_format': 'mp4',
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitleslangs': ['id', 'en'],
        'subtitlesformat': 'srt',
        'progress_hooks': [print_download_progress],
        'ignoreerrors': True,
        
        'retries': 5,
        'socket_timeout': 30,
    }

    print(f"Mulai mengunduh video & subtitle dari: {url}")
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        print(f"\nProses Download/Merge yt_dlp selesai. Memverifikasi file...")

    except Exception as e:
        print(f"Error tidak terduga saat download: {e}")
        return None, None

    subtitle_file_path = None
    for f in os.listdir(ASSETS_DIR):
        if f.startswith('source_video') and f.endswith('.srt'):
            subtitle_file_path = os.path.join(ASSETS_DIR, f)
            print(f"Subtitle ditemukan: {subtitle_file_path}")
            break
    
    if not subtitle_file_path:
        print("Subtitle tidak ditemukan (atau gagal diunduh - diabaikan).")

    max_wait_sec = 10 
    start_time = time.time()
    video_found = False
    file_exists = False
    
    while time.time() - start_time < max_wait_sec:
        if not file_exists:
            if os.path.exists(video_output_final):
                file_exists = True
                print("File video terdeteksi. Memverifikasi ukuran file...")
            else:
                print("Menunggu file video muncul di file system...")
        
        if file_exists:
            try:
                if os.path.getsize(video_output_final) > 0:
                    video_found = True
                    break 
                else:
                    print("File ditemukan tapi ukurannya 0, menunggu data (proses merge)...")
            except OSError as e:
                print(f"File terkunci, mencoba lagi... ({e})")
        
        time.sleep(0.5) 

    if video_found:
        print(f"File video terverifikasi (Ukuran: {os.path.getsize(video_output_final)} bytes).")
        return video_output_final, subtitle_file_path
    else:
        print("---------------------------------")
        print("--- ERROR KRITIS ---")
        if os.path.exists(video_output_final):
             print(f"Error: Video GAGAL di-merge. File ditemukan tapi ukurannya 0 bytes.")
        else:
             print(f"Error: Video GAGAL di-merge. File 'source_video.mp4' tidak ditemukan.")
        print("Ini 99% berarti FFmpeg Anda bermasalah (tidak terinstal atau tidak ada di PATH) ATAU koneksi internet gagal.")
        print("---------------------------------")
        return None, None


def get_clip_metadata(clip_id):
    """ Mengambil data satu klip dari file JSON """
    try:
        with open(METADATA_FILE, 'r') as f:
            all_clips_data = json.load(f)
        
        for clip_data in all_clips_data['clips']:
            if clip_data['id'] == clip_id:
                return clip_data
        return None
    except Exception:
        return None

# --- FUNGSI GENERATE DIEDIT DI SINI ---
def generate_final_clip(clip_id, source_video_path, srt_path, backsound_path=None):
    """
    Fungsi utama untuk memproduksi satu klip video 9:16.
    (Versi tanpa watermark)
    """
    print(f"\n--- Memulai Produksi Klip ID: {clip_id} ---")
    
    clip_data = get_clip_metadata(clip_id)
    if not clip_data:
        return None, f"Error: Tidak ada data untuk klip ID {clip_id}"
        
    style = load_style_template()
    video_res = style['video']['resolution'] # [720, 1280]
    
    start_time = srt_time_to_seconds(clip_data['start_time'])
    end_time = srt_time_to_seconds(clip_data['end_time'])
    duration = end_time - start_time
    
    if duration <= 0:
        return None, "Error: Durasi klip tidak valid (<= 0)."
    
    output_filename = os.path.join(CLIPS_DIR, f"clip_{clip_id}_{clip_data['clip_title'].replace(' ', '_')[:20]}.mp4")
    temp_clip_path = os.path.join(ASSETS_DIR, f"temp_clip_{clip_id}.mp4")

    # 2. Potong & Resize Video (FFmpeg)
    print("Memotong dan me-resize video (FFmpeg)...")
    try:
        (
            ffmpeg
            .input(source_video_path, ss=start_time, t=duration)
            .filter('crop', f'ih*9/16', 'ih') # Auto-crop tengah 9:16
            .filter('scale', video_res[0], video_res[1])
            .filter('setsar', '1')
            .output(temp_clip_path, vcodec='libx264', acodec='copy', preset='fast')
            .overwrite_output()
            .run(quiet=False) 
        )
        print("Video berhasil dipotong dan di-resize.")
    except ffmpeg.Error as e:
        error_msg = f"Error saat FFmpeg cropping: {e.stderr.decode() if e.stderr else str(e)}"
        print(error_msg)
        return None, error_msg

    # 3. Muat Video Hasil Potong ke MoviePy
    try:
        video_clip = VideoFileClip(temp_clip_path)
    except Exception as e:
        return None, f"Error: Gagal memuat klip sementara: {e}"

    # 4. Buat Overlay
    clips_to_composite = [video_clip]

    # 4a. Header
    header_clip = create_header_clip(clip_data['clip_title'], duration)
    clips_to_composite.append(header_clip)

    # --- 4b. Logo (Watermark) - BLOK INI DIHAPUS ---
    
    # 4c. Captions (dari SRT)
    if srt_path:
        caption_clips = create_subtitle_clips_from_srt(srt_path, start_time, end_time)
        clips_to_composite.extend(caption_clips)
    else:
        print("PERINGATAN: Tidak ada file SRT. Video akan dibuat tanpa caption.")

    # 5. Gabungkan Video & Overlay
    try:
        final_video = CompositeVideoClip(clips_to_composite, size=video_res)
    except Exception as e:
        print(f"Error saat CompositeVideoClip: {e}")
        for i, clip in enumerate(clips_to_composite):
            print(f"Klip {i}: size={clip.size}, duration={clip.duration}, has_mask={clip.mask is not None}")
        return None, f"Error saat menggabungkan klip: {e}"


    # 6. Audio
    if backsound_path:
        print("Menambahkan backsound...")
        final_audio_path = mix_audio_with_backsound(video_clip.audio.filename, backsound_path, duration)
        if final_audio_path:
            final_audio_clip = AudioFileClip(final_audio_path)
            final_video = final_video.set_audio(final_audio_clip)
        else:
            final_video = final_video.set_audio(video_clip.audio) # Fallback
    else:
        final_video = final_video.set_audio(video_clip.audio)

    # 7. Tulis File Final
    print(f"Menulis file final ke: {output_filename} (MoviePy)...")
    try:
        final_video.write_videofile(
            output_filename,
            codec="libx264",
            audio_codec="aac",
            temp_audiofile=os.path.join(ASSETS_DIR, f"temp_audio_{clip_id}.mp3"),
            preset="superfast",
            threads=4,
            fps=style['video']['fps']
        )
    except Exception as e:
        return None, f"Error saat menulis file video final: {e}"
    
    print(f"--- Klip ID: {clip_id} Selesai ---")
    
    # Bersihkan file sementara
    if os.path.exists(temp_clip_path): os.remove(temp_clip_path)
    if os.path.exists(os.path.join(ASSETS_DIR, "mixed_audio.mp3")):
        os.remove(os.path.join(ASSETS_DIR, "mixed_audio.mp3"))

    return output_filename, None