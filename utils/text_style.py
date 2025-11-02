# utils/text_style.py

# --- PERBAIKAN FINAL - PAKSA JANGAN GUNAKAN IMAGEMAGICK ---
import moviepy.config as conf
conf.IMAGEMAGICK_BINARY = None
# --- AKHIR PERBAIKAN ---


from moviepy.editor import TextClip, CompositeVideoClip, ColorClip
import json
import os # <-- PASTIKAN INI ADA
# --- TAMBAHKAN BASE_DIR UNTUK MEMPERBAIKI PATH FONT ---
from .config import TEMPLATE_FILE, BASE_DIR
# --- AKHIR TAMBAHAN ---

def load_style_template():
    """ Memuat file JSON template """
    try:
        with open(TEMPLATE_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"ERROR: {TEMPLATE_FILE} tidak ditemukan!")
        # Fallback (font "assets/Poppins-Bold.ttf")
        return json.loads('''
        {
          "font": "assets/Poppins-Bold.ttf", "caption_style": {"font_size": 48, "color": "#FFFFFF", "position": ["center", 0.65]},
          "header_style": {"font_size": 60, "color": "#FFFFFF", "position": ["center", 0.1], "bg_color": "#4A00E0", "bg_opacity": 1.0, "padding": 20},
          "animation": {"fade_in": 0.5, "fade_out": 0.5}, "video": {"resolution": [720, 1280], "fps": 24}
        }''')

# --- FUNGSI INI DIPERBAIKI ---
def get_absolute_font_path(font_path_from_json):
    """Mengubah path font relatif (dari JSON) menjadi path absolut."""
    if not os.path.isabs(font_path_from_json):
        # BASE_DIR adalah C:\...\clipfarm_free
        # font_path_from_json adalah 'assets/Poppins-Bold.ttf'
        abs_path = os.path.join(BASE_DIR, font_path_from_json)
        # Periksa apakah file benar-benar ada
        if os.path.exists(abs_path):
            return abs_path
        else:
            print(f"PERINGATAN: File font tidak ditemukan di {abs_path}. Mencari di sistem...")
            # Fallback ke font sistem jika file tidak ada
            return "Arial-Bold" # Font aman
    return font_path_from_json # Jika sudah absolut, kembalikan saja
# --- AKHIR FUNGSI BARU ---


def create_header_clip(text, duration):
    """
    Membuat klip header (teks + background) berdasarkan style.
    """
    style_data = load_style_template()
    header_style = style_data['header_style']
    video_res = style_data['video']['resolution']
    
    # --- PERBAIKAN PATH FONT ABSOLUT ---
    font_path = get_absolute_font_path(style_data['font'])
    # --- AKHIR PERBAIKAN ---

    text_clip = TextClip(
        txt=text,
        fontsize=header_style['font_size'],
        color=header_style['color'],
        font=font_path, # Gunakan path absolut
        size=(video_res[0] * 0.9, None), 
        method='caption' 
    )
    
    bg_clip = ColorClip(
        size=(int(text_clip.w + header_style['padding'] * 2), 
              int(text_clip.h + header_style['padding'] * 2)),
        color=header_style['bg_color']
    )
    
    header_with_bg = CompositeVideoClip(
        [bg_clip, text_clip.set_position('center')],
        size=bg_clip.size
    )

    return header_with_bg.set_position(header_style['position'], relative=True) \
                         .set_duration(duration) \
                         .fadein(style_data['animation']['fade_in']) \
                         .fadeout(style_data['animation']['fade_out'])

def create_caption_clip(text, font_size, color, font, video_width):
    """
    Membuat satu klip caption (teks putih)
    VERSI INI TIDAK LAGI MENGGUNAKAN STROKE
    """
    # 'font' di sini sudah absolut karena diubah di subtitle_generator.py
    return TextClip(
        txt=text,
        fontsize=font_size,
        color=color,
        font=font,
        method='caption',
        align='center',
        size=(video_width * 0.8, None)
    )