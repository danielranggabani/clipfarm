# utils/audio_tools.py

from moviepy.editor import VideoFileClip
import os
import yt_dlp
from pydub import AudioSegment
from .config import ASSETS_DIR, BACKSOUND_DIR

def extract_audio(video_file_path):
    """
    Mengekstrak audio dari file video dan menyimpannya sebagai MP3 128kbps.
    """
    if not os.path.exists(video_file_path):
        print(f"Error: File video tidak ditemukan di {video_file_path}")
        return None

    audio_output_path = os.path.join(ASSETS_DIR, "source_audio.mp3")
    
    if os.path.exists(audio_output_path):
        os.remove(audio_output_path)
            
    print(f"Mengekstrak audio dari {video_file_path}...")
    try:
        video_clip = VideoFileClip(video_file_path)
        
        if video_clip.audio is None:
            print("Error: Video ini tidak memiliki audio.")
            return None
            
        video_clip.audio.write_audiofile(
            audio_output_path, 
            codec='mp3', 
            bitrate='128k'
        )
        video_clip.close()
        
        print(f"Audio berhasil diekstrak ke: {audio_output_path}")
        return audio_output_path
        
    except Exception as e:
        print(f"Error saat ekstrak audio: {e}")
        return None

def download_backsound(url):
    """
    Mengunduh audio saja dari link YouTube (misal: lagu NCS).
    """
    output_path = os.path.join(BACKSOUND_DIR, 'backsound_%(id)s.mp3')
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': output_path,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '128',
        }],
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info_dict = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info_dict)
            
            # yt-dlp bisa menghasilkan .webm atau .m4a, kita pastikan .mp3
            base_name, _ = os.path.splitext(filename)
            final_filename = base_name + ".mp3"

            # Jika file aslinya bukan mp3, ganti nama
            if not os.path.exists(final_filename) and os.path.exists(filename):
                 os.rename(filename, final_filename)
            elif not os.path.exists(final_filename):
                 # Coba cek nama file yang paling mungkin
                 possible_exts = ['.m4a', '.webm', '.opus']
                 for ext in possible_exts:
                    if os.path.exists(base_name + ext):
                        os.rename(base_name + ext, final_filename)
                        break

            print(f"Backsound diunduh ke: {final_filename}")
            return final_filename
    except Exception as e:
        print(f"Gagal download backsound: {e}")
        return None

def mix_audio_with_backsound(main_audio_path, backsound_path, clip_duration_sec):
    """
    Menggabungkan audio utama dengan backsound.
    """
    try:
        main_audio = AudioSegment.from_file(main_audio_path)
        backsound = AudioSegment.from_file(backsound_path)

        if len(backsound) > clip_duration_sec * 1000:
            backsound = backsound[:clip_duration_sec * 1000]
            
        # Kecilkan volume backsound (turun 12 dB)
        backsound = backsound - 12 

        mixed_audio = main_audio.overlay(backsound)
        mixed_output_path = os.path.join(ASSETS_DIR, "mixed_audio.mp3")
        mixed_audio.export(mixed_output_path, format="mp3", bitrate="128k")
        
        print("Audio berhasil di-mix dengan backsound.")
        return mixed_output_path
        
    except Exception as e:
        print(f"Gagal mix audio: {e}")
        return main_audio_path # Fallback ke audio asli