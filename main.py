# main.py

import os
import sys

# --- INI ADALAH PERBAIKAN PATH ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(CURRENT_DIR)
sys.path.append(CURRENT_DIR)
# --- AKHIR PERBAIKAN ---

import streamlit as st
from utils.video_tools import download_video_and_subs, generate_final_clip
from utils.subtitle_generator import get_transcript
from utils.gemini_api import analyze_transcript_for_clips
from utils.audio_tools import download_backsound
from utils.config import ASSETS_DIR, CLIPS_DIR

# --- 1. Konfigurasi Halaman & Session State ---

st.set_page_config(
    page_title="ClipFarm Lite",
    page_icon="🎬",
    layout="wide"
)

# Inisialisasi session state
if 'analysis_done' not in st.session_state:
    st.session_state.analysis_done = False
if 'source_video_path' not in st.session_state:
    st.session_state.source_video_path = ""
if 'srt_file_path' not in st.session_state:
    st.session_state.srt_file_path = ""
if 'analysis_result' not in st.session_state:
    st.session_state.analysis_result = None
# Hapus session state watermark
if 'backsound_path' not in st.session_state:
    st.session_state.backsound_path = None

# --- 2. Tampilan Sidebar (Input Opsi) ---

with st.sidebar:
    st.title("🎨 Opsi Klip")
    
    backsound_url = st.text_input("Link YouTube Backsound (Opsional)")
    
    # --- LOGO UPLOADER DIHAPUS DARI SINI ---
    
    if backsound_url:
        st.info("Backsound akan diunduh saat klip dibuat.")

# --- 3. Tampilan Utama ---

st.title("🎬 ClipFarm Lite")
st.markdown("Alternatif OpusClip gratis, ringan, dan *open-source*.")

# --- Input Video ---
youtube_url = st.text_input("1. Masukkan Link YouTube Video Panjang", 
                            placeholder="Contoh: https://www.youtube.com/watch?v=...")

if st.button("2. Analisis Video (Gemini)", use_container_width=True, type="primary"):
    if not youtube_url:
        st.error("Silakan masukkan link YouTube terlebih dahulu.")
    else:
        with st.spinner("Menganalisis video... (Ini bisa memakan waktu beberapa menit)"):
            try:
                # 1. Download Video & Subs
                st.write("Mulai mengunduh video dan subtitle...")
                video_path, srt_path = download_video_and_subs(youtube_url)
                if not video_path:
                    st.error("Gagal mengunduh video. Cek kembali link atau koneksi Anda, atau pastikan FFmpeg terinstal.")
                    st.stop()
                
                st.session_state.source_video_path = video_path
                st.session_state.srt_file_path = srt_path
                st.write(f"Video tersimpan di: {video_path}")
                st.write(f"Subtitle: {srt_path if srt_path else 'Tidak ditemukan (akan generate manual)'}")

                # 2. Dapatkan Transkrip
                st.write("Membuat transkrip...")
                transcript = get_transcript(video_path, srt_path)
                if "Error:" in transcript or not transcript:
                    st.error(f"Gagal membuat transkrip: {transcript}")
                    st.stop()

                # 3. Analisis dengan Gemini
                st.write("Mengirim transkrip ke Gemini API...")
                result, error = analyze_transcript_for_clips(transcript)
                if error:
                    st.error(f"Gagal menganalisis: {error}")
                    st.stop()
                
                st.session_state.analysis_result = result
                st.session_state.analysis_done = True
                st.success("Analisis selesai! Hasil klip ada di bawah.")
            
            except Exception as e:
                st.error(f"Terjadi kesalahan: {e}")

# --- 4. Tampilan Hasil Analisis & Tombol Generate ---

if st.session_state.analysis_done and st.session_state.analysis_result:
    st.header("✨ 3. Pilih Klip untuk Dibuat")
    
    clips = st.session_state.analysis_result.get('clips', [])
    
    if not clips:
        st.warning("Gemini tidak menemukan klip yang menarik dari video ini.")
    
    for clip in clips:
        clip_id = clip['id']
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.subheader(f"Klip {clip_id}: {clip['clip_title']}")
            st.info(f"Timestamp: **{clip['start_time']} - {clip['end_time']}** (Durasi: {clip['duration']} detik)")
            st.write(f"**Hook:** {clip['hook']}")
            st.write(f"**Alasan:** {clip['reason']}")
        
        with col2:
            if st.button(f"🚀 Buat Klip {clip_id}", key=f"btn_{clip_id}", use_container_width=True):
                with st.spinner(f"Membuat klip {clip_id}... Ini adalah proses berat, mohon tunggu..."):
                    try:
                        # Cek dan download backsound jika ada
                        if backsound_url and not st.session_state.backsound_path:
                            st.write("Mengunduh backsound...")
                            bs_path = download_backsound(backsound_url)
                            st.session_state.backsound_path = bs_path
                        
                        # Generate Klip (watermark_path DIHAPUS)
                        final_clip_path, error = generate_final_clip(
                            clip_id=clip_id,
                            source_video_path=st.session_state.source_video_path,
                            srt_path=st.session_state.srt_file_path,
                            backsound_path=st.session_state.backsound_path
                        )
                        
                        if error:
                            st.error(f"Gagal membuat klip {clip_id}: {error}")
                        else:
                            st.success(f"Klip {clip_id} berhasil dibuat!")
                            st.video(final_clip_path)
                            
                            with open(final_clip_path, "rb") as f:
                                st.download_button(
                                    label=f"Download Klip {clip_id}",
                                    data=f,
                                    file_name=os.path.basename(final_clip_path),
                                    mime="video/mp4"
                                )
                    
                    except Exception as e:
                        st.error(f"Terjadi kesalahan fatal saat membuat klip: {e}")