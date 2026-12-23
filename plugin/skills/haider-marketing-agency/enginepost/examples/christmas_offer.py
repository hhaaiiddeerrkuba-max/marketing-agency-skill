"""Example: a seasonal offer post with realistic hanging baubles, in every size from one build().
Fictional brand and prices (example only). Run:  python3 christmas_offer.py OUT_DIR
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from postkit import Post, render_all
import objects3d as O

PAL = dict(background='#F1EEEC', ink='#3F2B26', primary='#9C221A', secondary='#B18C89',
           accent='#C9A04A', surface='#FBF8F6', muted='#B18C89', highlight='#E2CDBC')
TB, LZ, TR = 'Tajawal-ExtraBold', 'Lalezar-Regular', 'Tajawal-Regular'


def hang(p, x, y, s, sprite, bow=False):
    """string from the top edge to the cap, then the bauble (with its own soft shadow)."""
    p.draw(lambda c: (c.set_source_rgb(*p.col('accent')), c.set_line_width(max(1.2, p.w / 540)), c.move_to(x, 0),
                      c.line_to(x, y - s * 0.62), c.stroke()))
    p.put(sprite, x, y, shadow=dict(dx=s * .12, dy=s * .2, s=s * .2, op=.22))


def build(p):
    """Vertical stack (title, price, list, footer) centred in the safe band; baubles hang
    beside the stack, never over text. Same code for 4:5, 1:1 and 9:16."""
    import cv2
    W, H = p.w, p.h
    tall = H / W > 1.5
    u = min(W, H) / 1080 * (1.18 if tall else 1.0)   # stories get bigger type
    gap = 44 * u
    blocks = [('title', 120 * u), ('price', 160 * u), ('panel', 250 * u), ('foot', 60 * u)]
    total = sum(h for _, h in blocks) + gap * (len(blocks) - 1)
    top, bot = (H * .14, H * .80) if tall else (H * .18, H * .95)
    y = top + max((bot - top - total) / 2, 0)
    pos = {}
    for k, h in blocks:
        pos[k] = (y, h); y += h + gap
    p.gradient('#F4F1EF', '#E9E1DA', 90)
    col = p.rr_mask(W * .3, -80 * u, W * .4, pos['price'][0] + 80 * u, 70 * u)
    p.shadow(col, dy=18 * u, s=36 * u, op=.14); p.clay(col, 'highlight', .35, .1, 14 * u)
    for (x, yy, s, c, m) in ((0.0, pos['title'][0] - 90 * u, 190, 'primary', 'gloss'), (1.0, pos['panel'][0] + 40 * u, 170, 'accent', 'glitter')):
        rgb, a = O.bauble(p, s * u, c, m, band=None)
        a = cv2.GaussianBlur(a, (0, 0), 9 * u * p.K); rgb = cv2.GaussianBlur(rgb, (0, 0), 9 * u * p.K)
        p.put((rgb, a), W * x, yy)
    py, ph = pos['price']
    hang(p, W * .11, py + ph / 2, 190 * u, O.bauble(p, 190 * u, 'primary', 'gloss', band='accent', seed=11))
    ty, th = pos['title']
    hang(p, W * .86, ty - 110 * u, 140 * u, O.bauble(p, 140 * u, 'accent', 'glitter', band=None, seed=12))
    hang(p, W * .93, py + ph / 2, 96 * u, O.bauble(p, 96 * u, 'secondary', 'satin', band='accent', seed=13))
    p.text('عروض نهاية السنة', TB, 84 * u, 'ink', cx=W / 2, cy=ty + th / 2, shadow=.15)
    pc = p.rr_mask(W / 2 - 270 * u, py, 540 * u, ph, 40 * u)
    p.shadow(pc, dy=18 * u, s=26 * u, op=.18); p.clay(pc, 'surface', .6, .1, 10 * u)
    cy = py + ph / 2
    x, _, _, _ = p.text('35', TB, 110 * u, 'ink', right=W / 2 + 230 * u, cy=cy, rtl=False)
    p.text('ألف', LZ, 52 * u, 'ink', right=x - 8 * u, cy=cy + 12 * u)
    bx, by, bw, bh = p.text('50', TB, 66 * u, 'secondary', left=W / 2 - 230 * u, cy=cy + 4 * u, rtl=False)
    p.text('بدل', LZ, 44 * u, 'secondary', left=bx + bw + 10 * u, cy=cy + 8 * u)
    p.fill('primary', p.mask(lambda c: (c.set_line_width(5 * u), c.move_to(bx + 4 * u, by + bh - 8 * u), c.line_to(bx + bw - 4 * u, by + 10 * u), c.stroke())))
    qy, qh = pos['panel']
    panel = p.rr_mask(W * .06, qy, W * .88, qh, 46 * u)
    p.shadow(panel, dy=22 * u, s=30 * u, op=.25); p.fill('ink', panel, op=.93); p.rim(panel, .2, 3 * u)
    for i, t in enumerate(['تغليف هدية مجاني', 'توصيل لكل المحافظات', 'بطاقة تهنئة باسمك']):
        yy = qy + 58 * u + i * 68 * u
        p.put(O.check(p, 44 * u, 'primary', 'clay'), W * .86, yy)
        p.text(t, LZ, 42 * u, 'highlight', right=W * .81, cy=yy + 4 * u)
    p.put(O.gift(p, 190 * u, 'primary', 'accent'), W * .2, qy + qh / 2, shadow=dict(dy=10 * u, s=14 * u, op=.3))
    fy, fh = pos['foot']
    p.text('متجر نجمة · مثال توضيحي', TB, 40 * u, 'primary', cx=W / 2, cy=fy + fh / 2)
    if tall:   # stories: a calm call to action in the lower band, above the reply bar
        p.text('اسحب للأعلى واطلب', TB, 44 * u, 'ink', cx=W / 2, cy=H * .86)
    p.vignette(.18, .22); p.grain(.006)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    print(render_all(build, os.path.join(out, 'christmas_offer'), sizes=('Z2', 'Z3', 'Z1'), pal=PAL, double=()))
