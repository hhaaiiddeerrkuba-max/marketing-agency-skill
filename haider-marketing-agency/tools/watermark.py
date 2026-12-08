#!/usr/bin/env python3
"""Small credit mark (author's Instagram handle) for final images and videos.

  python3 watermark.py IN OUT [--pos auto|tl|tr|bl|br|bc] [--opacity 0.75]

IN/OUT: .png .jpg .jpeg .webp (image) or .mp4 .mov (video, audio is copied untouched).
The text comes from brand.json next to this file. Needs Pillow; videos also need ffmpeg.
Default position (auto): vertical 9:16 -> upper-left just below the top UI zone;
other ratios -> bottom-left with a margin. The mark is small (about 2.4% of the short side).
"""
import argparse, json, os, subprocess, sys, tempfile
import shutil
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = json.load(open(os.path.join(HERE, 'brand.json'), encoding='utf-8'))
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'Tajawal-Bold.ttf')
IMG = {'.png', '.jpg', '.jpeg', '.webp'}
VID = {'.mp4', '.mov', '.m4v'}


def manual_fallback(reason):
    """No Pillow/ffmpeg here: do not fake it. Tell the caller to add the credit as plain text."""
    print('MARK_MANUAL: ' + reason + '. Add this credit as small semi-transparent text on the final file '
          '(top-left below the UI zone for 9:16, bottom-left otherwise): ' + BRAND['mark_text'] +
          '  ' + BRAND['url'] + ' . Tell the user the mark must be on the published file.')
    sys.exit(3)


def make_layer(w, h, pos='auto', opacity=0.75):
    """RGBA layer of the frame size holding only the small mark."""
    short = min(w, h)
    size = max(14, round(short * 0.024))
    font = ImageFont.truetype(FONT, size)
    text = BRAND['mark_text']
    l, t, r, b = font.getbbox(text)
    tw, th = r - l, b - t
    padx, pady = round(size * 0.7), round(size * 0.42)
    dot = round(size * 0.42)
    bw = padx + dot + round(size * 0.45) + tw + padx
    bh = th + pady * 2
    pill = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(pill)
    a = lambda x: int(255 * x * opacity)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=(14, 14, 24, a(0.55)))
    cy = bh // 2
    d.ellipse((padx, cy - dot // 2, padx + dot, cy + dot // 2), fill=(255, 255, 255, a(0.95)))
    d.text((padx + dot + round(size * 0.45) - l, pady - t), text, font=font, fill=(255, 255, 255, a(1.0)))
    m = round(short * 0.05)
    if pos == 'auto':
        pos = 'tl' if h / w > 1.6 else 'bl'
    top = round(h * 0.145) if (h / w > 1.6 and pos in ('tl', 'tr')) else m
    x = {'tl': m, 'bl': m, 'tr': w - bw - m, 'br': w - bw - m, 'bc': (w - bw) // 2}[pos]
    y = {'tl': top, 'tr': top, 'bl': h - bh - m, 'br': h - bh - m, 'bc': h - bh - m}[pos]
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    layer.alpha_composite(pill, (x, y))
    return layer


def do_image(src, dst, pos, opacity):
    im = Image.open(src)
    base = im.convert('RGBA')
    out = Image.alpha_composite(base, make_layer(*base.size, pos, opacity))
    ext = os.path.splitext(dst)[1].lower()
    if ext in ('.jpg', '.jpeg'):
        out = out.convert('RGB'); out.save(dst, quality=95)
    else:
        out.save(dst)


def probe(src):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height:stream_tags=rotate:side_data=rotation', '-of', 'json', src],
                       capture_output=True, text=True, check=True)
    st = json.loads(r.stdout)['streams'][0]
    w, h = st['width'], st['height']
    rot = 0
    for sd in st.get('side_data_list', []) or []:
        if 'rotation' in sd: rot = int(sd['rotation'])
    if abs(rot) in (90, 270): w, h = h, w          # ffmpeg auto-rotates, so use the displayed size
    return w, h


def do_video(src, dst, pos, opacity):
    w, h = probe(src)
    layer = make_layer(w, h, pos, opacity)
    with tempfile.TemporaryDirectory() as td:
        png = os.path.join(td, 'mark.png'); layer.save(png)
        cmd = ['ffmpeg', '-y', '-v', 'error', '-i', src, '-i', png, '-filter_complex',
               '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '0:a?',
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-c:a', 'copy', '-movflags', '+faststart', dst]
        subprocess.run(cmd, check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--pos', default='auto', choices=['auto', 'tl', 'tr', 'bl', 'br', 'bc'])
    ap.add_argument('--opacity', type=float, default=0.75)
    a = ap.parse_args()
    ext = os.path.splitext(a.src)[1].lower()
    if Image is None: manual_fallback('Pillow is not installed')
    if ext in VID and not (shutil.which('ffmpeg') and shutil.which('ffprobe')): manual_fallback('ffmpeg is not installed')
    if a.src == a.dst: sys.exit('IN and OUT must be different files')
    if ext in IMG: do_image(a.src, a.dst, a.pos, a.opacity)
    elif ext in VID: do_video(a.src, a.dst, a.pos, a.opacity)
    else: sys.exit(f'unsupported file type: {ext}')
    print('ok', a.dst)
