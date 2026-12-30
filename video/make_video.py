"""BiLiRevert 介绍视频生成器：PIL 逐帧绘制 + numpy 合成配乐 + ffmpeg 编码。

用法：
  python make_video.py                 # 渲染完整视频 -> video/out/BiLiRevert.mp4
  python make_video.py --preview 3 22  # 只导出指定秒数的预览帧 PNG
  python make_video.py --audio         # 只生成配乐 wav
"""
import sys, os, math, wave, random, colorsys, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

W, H, FPS = 1920, 1080, 30
BPM = 120
BEAT = 60 / BPM
DUR = 48.0
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')

PINK = (251, 114, 153)
BLUE = (0, 174, 236)
BG = (14, 16, 21)
FG = (236, 238, 242)
SUB = (148, 154, 166)
BTN = (40, 43, 50)
FONT_B = 'C:/Windows/Fonts/msyhbd.ttc'
FONT_R = 'C:/Windows/Fonts/msyh.ttc'


# ───────────────────────── 通用工具 ─────────────────────────
@functools.lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def prog(t, t0, dur):
    return clamp((t - t0) / dur)


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_io(p):
    return p * p * (3 - 2 * p)


def back_out(p, s=1.7):
    p -= 1
    return 1 + p * p * ((s + 1) * p + s)


def lerp(a, b, p):
    return a + (b - a) * p


def scene_alpha(t, t0, t1, fi=0.3, fo=0.3):
    return min(prog(t, t0, fi), 1 - prog(t, t1 - fo, fo))


@functools.lru_cache(1024)
def rich(segs, size, bold=True):
    """segs: ((文本, 颜色), ...) -> 透明底文字图块，基线统一"""
    f = font(size, bold)
    asc, desc = f.getmetrics()
    w = int(sum(f.getlength(s) for s, _ in segs)) + 4
    im = Image.new('RGBA', (w, asc + desc + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 2
    for s, c in segs:
        d.text((x, 2), s, font=f, fill=tuple(c) + (255,))
        x += f.getlength(s)
    return im


def T(s, size, color=FG, bold=True):
    return rich(((s, color),), size, bold)


def paste(dst, tile, x, y, alpha=1.0, scale=1.0, anchor='mm'):
    if alpha <= 0.004 or tile is None:
        return
    if abs(scale - 1) > 1e-3:
        tile = tile.resize((max(1, int(tile.width * scale)), max(1, int(tile.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        tile = tile.copy()
        tile.putalpha(tile.getchannel('A').point(lambda v, a=alpha: int(v * a)))
    w, h = tile.size
    if anchor == 'mm':
        x, y = x - w / 2, y - h / 2
    elif anchor == 'mt':
        x = x - w / 2
    dst.paste(tile, (int(round(x)), int(round(y))), tile)


def ss_canvas(w, h, ss=3):
    im = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def ss_done(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


# ───────────────────────── 背景 ─────────────────────────
def _make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32) + np.array(BG, np.float32)
    # 细网格
    grid = ((xx % 64) < 1.2) | ((yy % 64) < 1.2)
    base[grid] += 7
    # 暗角
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)
    base *= (1 - 0.55 * r ** 2)[..., None]
    # 两团光晕（粉、蓝）
    g1 = np.exp(-(((xx - W * 0.18) / 520) ** 2 + ((yy - H * 0.2) / 420) ** 2))
    g2 = np.exp(-(((xx - W * 0.85) / 600) ** 2 + ((yy - H * 0.85) / 460) ** 2))
    glow = g1[..., None] * np.array(PINK, np.float32) * 0.16 + g2[..., None] * np.array(BLUE, np.float32) * 0.14
    return base, glow


BG_BASE, BG_GLOW = _make_bg()


def beat_pulse(t):
    if 14 <= t < 42:
        return math.exp(-((t - 14) % BEAT) / 0.14)
    return 0.0


def background(t):
    k = 0.75 + 0.55 * beat_pulse(t)
    return Image.fromarray(np.clip(BG_BASE + BG_GLOW * k, 0, 255).astype(np.uint8))


# ───────────────────────── 首页示意：卡片 ─────────────────────────
CW, CH, THH, GAP = 300, 262, 169, 24
GY = 230
GRID_W = CW * 3 + GAP * 2


def card_hue(k, i):
    rng = random.Random(k * 97 + i * 13 + 5)
    return (k * 0.21 + i * 0.137 + rng.random() * 0.05) % 1


def hsv(h, s, v):
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))


@functools.lru_cache(None)
def card_tile(k, i):
    ss = 2
    w, h, th = CW * ss, CH * ss, THH * ss
    rng = random.Random(k * 31 + i * 7 + 1)
    hue = card_hue(k, i)
    c1 = np.array(hsv(hue, .5, .95), np.float32)
    c2 = np.array(hsv((hue + .15) % 1, .75, .45), np.float32)
    yy, xx = np.mgrid[0:th, 0:w]
    g = ((xx / w) * .6 + (yy / th) * .4)[..., None]
    # 先在 RGB 图上画（半透明图形才会与底色混合），最后再加圆角 alpha
    thumb = Image.fromarray((c1 * (1 - g) + c2 * g).astype(np.uint8))
    d = ImageDraw.Draw(thumb, 'RGBA')
    cx, cy, r = rng.uniform(.25, .75) * w, rng.uniform(.3, .6) * th, rng.uniform(.18, .3) * th
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 55))
    pts = [(0, th)] + [(x * w / 5, th * rng.uniform(.55, .85)) for x in range(6)] + [(w, th)]
    d.polygon(pts, fill=(0, 0, 0, 55))
    dur = f"{rng.randint(1, 15):02d}:{rng.randint(0, 59):02d}"
    f = font(17 * ss, False)
    bw = f.getlength(dur) + 16 * ss
    d.rounded_rectangle([w - bw - 10 * ss, th - 36 * ss, w - 10 * ss, th - 10 * ss], radius=6 * ss, fill=(0, 0, 0, 140))
    d.text((w - bw - 2 * ss, th - 35 * ss), dur, font=f, fill=(255, 255, 255, 235))
    m = Image.new('L', (w, th), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, th - 1], radius=12 * ss, fill=255)
    thumb = thumb.convert('RGBA')
    thumb.putalpha(m)
    card = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    card.paste(thumb, (0, 0), thumb)
    d2 = ImageDraw.Draw(card)
    d2.rounded_rectangle([0, th + 16 * ss, w * rng.uniform(.75, .95), th + 34 * ss], radius=8 * ss, fill=(196, 200, 208, 255))
    d2.rounded_rectangle([0, th + 46 * ss, w * rng.uniform(.45, .65), th + 64 * ss], radius=8 * ss, fill=(196, 200, 208, 255))
    d2.rounded_rectangle([0, th + 80 * ss, w * rng.uniform(.28, .4), th + 92 * ss], radius=6 * ss, fill=(96, 101, 112, 255))
    return card.resize((CW, CH), Image.LANCZOS)


def card_xy(gx, i):
    return gx + (i % 3) * (CW + GAP), GY + (i // 3) * (CH + GAP)


def card_state(t, i, init, trans):
    """返回 (显示的组号, 翻转缩放系数, 是否稳定)"""
    cur = init
    for tt, a, b in trans:
        p = prog(t, tt + i * 0.035, 0.36)
        if p >= 1:
            cur = b
        elif p > 0:
            return (a if p < .5 else b), abs(math.cos(math.pi * p)), False
        else:
            break
    return cur, 1.0, True


def draw_feed(img, t, gx, init, trans, a):
    paste(img, T('首页推荐', 30, SUB), gx, GY - 62, a, anchor='lt')
    for i in range(6):
        k, sx, _ = card_state(t, i, init, trans)
        x, y = card_xy(gx, i)
        tile = card_tile(k, i)
        if sx < 0.999:
            tile = tile.resize((max(1, int(CW * sx)), CH), Image.BILINEAR)
        paste(img, tile, x + CW / 2, y + CH / 2, a)


def draw_highlight(img, gx, i, label, color, p, a):
    if p <= 0:
        return
    x, y = card_xy(gx, i)
    pad = 7
    w, h = CW + pad * 2, THH + pad * 2
    im, d = ss_canvas(w, h)
    d.rounded_rectangle([2, 2, w * 3 - 3, h * 3 - 3], radius=16 * 3, outline=tuple(color) + (255,), width=5 * 3)
    paste(img, ss_done(im, w, h), x + CW / 2, y + THH / 2, a * p, scale=lerp(1.08, 1, ease_out(p)))
    paste(img, pill(label, color), x + CW - 10, y - 4, a * p, scale=back_out(p) if p < 1 else 1)


@functools.lru_cache(None)
def pill(s, color, size=26, fg=(255, 255, 255)):
    tt = T(s, size, fg)
    w, h = tt.width + 36, tt.height + 14
    im, d = ss_canvas(w, h)
    d.rounded_rectangle([0, 0, w * 3 - 1, h * 3 - 1], radius=h * 3 // 2, fill=tuple(color) + (255,))
    im = ss_done(im, w, h)
    im.paste(tt, (18, 7), tt)
    return im


# ───────────────────────── 按钮 / 图标 ─────────────────────────
def icon_refresh(d, cx, cy, r, col, lw):
    d.arc([cx - r, cy - r, cx + r, cy + r], 40, 320, fill=col, width=lw)
    ang = math.radians(40)
    px, py = cx + r * math.cos(ang), cy + r * math.sin(ang)
    s = lw * 2.2
    d.polygon([(px - s, py - s * 0.2), (px + s, py - s * 0.2), (px, py + s * 1.3)], fill=col)


def icon_undo(d, cx, cy, r, col, lw):
    d.arc([cx - r, cy - r * 0.8, cx + r, cy + r * 1.2], 180, 345, fill=col, width=lw)
    px, py = cx - r + lw * 0.6, cy + r * 0.2
    s = lw * 2.0
    d.polygon([(px - s, py - s * 0.6), (px + s, py - s * 0.6), (px, py + s * 1.1)], fill=col)


@functools.lru_cache(None)
def button_tile(kind):
    ss = 3
    chars = '换一换' if kind == 'roll' else '回退'
    w, h = 80, 34 * len(chars) + 78
    im, d = ss_canvas(w, h, ss)
    d.rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=14 * ss, fill=BTN + (255,), outline=(64, 68, 78, 255), width=ss)
    col = (226, 229, 235, 255)
    (icon_refresh if kind == 'roll' else icon_undo)(d, w * ss / 2, 32 * ss, 12 * ss, col, int(3 * ss))
    f = font(25 * ss)
    for j, c in enumerate(chars):
        d.text((w * ss / 2, (70 + j * 34) * ss), c, font=f, fill=col, anchor='mm')
    return ss_done(im, w, h)


def click_bump(t, clicks):
    for c in clicks:
        if 0 <= t - c < 0.25:
            return math.sin(math.pi * (t - c) / 0.25)
    return 0.0


def draw_button(img, kind, x, y, t, clicks, a, dim=False):
    tile = button_tile(kind)
    sc = 1 - 0.1 * click_bump(t, clicks)
    paste(img, tile, x + tile.width / 2, y + tile.height / 2, a * (0.38 if dim else 1), scale=sc)
    for c in clicks:  # 点击时的粉色光圈
        p = prog(t, c, 0.45)
        if 0 < p < 1:
            im, d = ss_canvas(tile.width + 40, tile.height + 40, 2)
            d.rounded_rectangle([4, 4, (tile.width + 40) * 2 - 5, (tile.height + 40) * 2 - 5], radius=36,
                                outline=PINK + (255,), width=6)
            paste(img, ss_done(im, tile.width + 40, tile.height + 40), x + tile.width / 2, y + tile.height / 2,
                  a * (1 - p), scale=lerp(0.85, 1.08, ease_out(p)))
    return tile.width, tile.height


# ───────────────────────── 光标 ─────────────────────────
@functools.lru_cache(None)
def cursor_tile():
    s = 3
    pts = [(0, 0), (0, 36), (9, 28), (15, 42), (21, 39), (15, 26), (27, 26)]
    im, d = ss_canvas(34, 48, s)
    d.polygon([(x * s + 6, y * s + 6) for x, y in pts], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=2 * s)
    return ss_done(im, 34, 48)


def draw_cursor(img, t, keys, clicks, a):
    if t < keys[0][0]:
        x, y = keys[0][1:]
    else:
        x, y = keys[-1][1:]
        for (t0, x0, y0), (t1, x1, y1) in zip(keys, keys[1:]):
            if t0 <= t < t1:
                p = ease_io(prog(t, t0, t1 - t0))
                x, y = lerp(x0, x1, p), lerp(y0, y1, p)
                break
    for c in clicks:
        p = prog(t, c, 0.4)
        if 0 < p < 1:
            r = int(10 + 36 * ease_out(p))
            im, d = ss_canvas(2 * r + 8, 2 * r + 8, 2)
            d.ellipse([4, 4, (2 * r + 8) * 2 - 5, (2 * r + 8) * 2 - 5], outline=(255, 255, 255, 255), width=5)
            paste(img, ss_done(im, 2 * r + 8, 2 * r + 8), x, y, a * (1 - p))
    sc = 1 - 0.15 * click_bump(t, clicks)
    tile = cursor_tile()
    paste(img, tile, x - 2, y - 2, a, scale=sc, anchor='lt')


# ───────────────────────── 字幕 ─────────────────────────
def caption(img, t, items, y=905, a=1.0):
    for t0, t1, segs in items:
        if t0 - 0.01 <= t < t1:
            p = min(ease_out(prog(t, t0, 0.35)), 1 - prog(t, t1 - 0.25, 0.25))
            paste(img, rich(segs, 46), W / 2, y + 18 * (1 - p), a * p)


# ───────────────────────── 场景 1：痛点 0–6s ─────────────────────────
def scene1(img, t):
    a = scene_alpha(t, 0, 6, 0.01)
    lines = [
        (0.4, (('你有没有过这种时候？', SUB),), 46, 380),
        (1.8, (('手滑点了', FG), ('「换一换」', BLUE)), 112, 520),
        (3.4, (('刚看中的视频，再也找不到了', PINK),), 60, 680),
    ]
    for t0, segs, sz, y in lines:
        p = ease_out(prog(t, t0, 0.6))
        shake = math.sin(t * 90) * 7 * (1 - prog(t, t0, 0.5)) if t0 == 3.4 and t > t0 else 0
        paste(img, rich(segs, sz), W / 2 + shake, y + 50 * (1 - p), a * p)


# ───────────────────────── 场景 2：手滑 6–14s ─────────────────────────
def scene2(img, t):
    a = scene_alpha(t, 6, 14)
    gx = (W - GRID_W - 108) // 2
    trans = [(10.0, 0, 1)]
    draw_feed(img, t, gx, 0, trans, a)
    bx = gx + GRID_W + 28
    tw, th = draw_button(img, 'roll', bx, GY, t, [10.0], a)
    if t < 10.0:
        draw_highlight(img, gx, 1, '待会看', PINK, ease_out(prog(t, 6.8, 0.4)), a)
    else:
        p = ease_out(prog(t, 10.9, 0.4))
        x, y = card_xy(gx, 1)
        paste(img, pill('刚才那个呢？', (90, 96, 110)), x + CW / 2, y + THH / 2, a * p, scale=back_out(p) if p < 1 else 1)
    caption(img, t, [
        (6.4, 9.9, (('刷到一个感兴趣的视频，准备', FG), ('待会儿再看', PINK), ('……', FG))),
        (10.4, 13.8, (('手一滑点了', FG), ('「换一换」', BLUE), ('，它就这么没了', FG))),
    ], a=a)
    draw_cursor(img, t, [(6, 1700, 980), (8.4, 1700, 980), (9.6, bx + tw / 2 + 6, GY + th / 2 + 10), (11.5, bx + tw / 2 + 6, GY + th / 2 + 10), (12.6, bx + 160, GY + 520)], [10.0], a)


# ───────────────────────── 场景 3：Logo 14–20s ─────────────────────────
@functools.lru_cache(None)
def logo_icon(size=170):
    im, d = ss_canvas(size, size, 3)
    s = size * 3
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 4, fill=PINK + (255,))
    icon_undo(d, s / 2, s / 2 - s * 0.04, s * 0.26, (255, 255, 255, 255), int(s * 0.075))
    return ss_done(im, size, size)


def scene3(img, t):
    a = scene_alpha(t, 14, 20, 0.05)
    name = 'BiLiRevert'
    f = font(150)
    tw = f.getlength(name)
    icon = logo_icon()
    total = icon.width + 44 + tw
    x0 = (W - total) / 2
    cy = 470
    p = prog(t, 14.1, 0.5)
    paste(img, icon, x0 + icon.width / 2, cy, a * min(1, p * 3), scale=back_out(p) if p < 1 else 1)
    x = x0 + icon.width + 44
    for j, ch in enumerate(name):
        p = prog(t, 14.3 + j * 0.06, 0.45)
        col = PINK if ch in 'BR' else FG
        tile = T(ch, 150, col)
        paste(img, tile, x + f.getlength(ch) / 2, cy - 4 - 90 * (1 - back_out(p)) if p < 1 else cy - 4,
              a * min(1, p * 2.5))
        x += f.getlength(ch)
    # 下划线
    p = ease_out(prog(t, 15.0, 0.5))
    if p > 0:
        bar = Image.new('RGBA', (max(1, int(total * p)), 8), PINK + (255,))
        paste(img, bar, W / 2, cy + 112, a)
    p = ease_out(prog(t, 16.0, 0.5))
    paste(img, rich((('B站首页推荐 · ', FG), ('一键回退', PINK)), 52), W / 2, 660 + 30 * (1 - p), a * p)
    p = prog(t, 16.8, 0.4)
    paste(img, pill('Tampermonkey 用户脚本', (52, 56, 66), 28, SUB), W / 2, 760, a * min(1, p * 2),
          scale=back_out(p) if p < 1 else 1)


# ───────────────────────── 场景 4：演示 20–36s ─────────────────────────
S4_ROLL = [21.0, 22.5, 24.0]
S4_REV = [27.0, 28.5, 30.0]
S4_OPS = [(21.0, 'push', 0), (22.5, 'push', 1), (24.0, 'push', 2), (27.0, 'pop', 0), (28.5, 'pop', 0), (30.0, 'pop', 0)]


def stack_items(t):
    """返回 [(组号, 入栈时间, 出栈时间或 None)]"""
    items = []
    for tt, op, k in S4_OPS:
        if t < tt:
            break
        if op == 'push':
            items.append([k, tt, None])
        else:
            for it in reversed(items):
                if it[2] is None:
                    it[2] = tt
                    break
    return items


def stack_count(t):
    return sum(1 for it in stack_items(t) if it[2] is None)


@functools.lru_cache(None)
def stack_slot_tile(k):
    w, h = 300, 96
    im, d = ss_canvas(w, h, 2)
    d.rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=28, fill=(36, 39, 46, 255), outline=(80, 85, 96, 255), width=3)
    for i in range(6):
        cx, cy = 24 + (i % 3) * 58, 16 + (i // 3) * 34
        d.rounded_rectangle([cx * 2, cy * 2, (cx + 50) * 2, (cy + 28) * 2], radius=10, fill=hsv(card_hue(k, i), .5, .9) + (255,))
    im = ss_done(im, w, h)
    tt = T(f'第 {k + 1} 组', 26, SUB)
    im.paste(tt, (206, (h - tt.height) // 2), tt)
    return im


@functools.lru_cache(None)
def stack_empty_tile():
    w, h = 300, 96
    im, d = ss_canvas(w, h, 2)
    for x in range(0, w * 2, 28):  # 虚线框
        d.line([(x, 1), (x + 14, 1)], fill=(70, 74, 84, 255), width=3)
        d.line([(x, h * 2 - 2), (x + 14, h * 2 - 2)], fill=(70, 74, 84, 255), width=3)
    for y in range(0, h * 2, 28):
        d.line([(1, y), (1, y + 14)], fill=(70, 74, 84, 255), width=3)
        d.line([(w * 2 - 2, y), (w * 2 - 2, y + 14)], fill=(70, 74, 84, 255), width=3)
    return ss_done(im, w, h)


def draw_stack(img, t, x, y, a):
    paste(img, rich((('历史栈', FG), ('  最多 3 组', SUB)), 30), x, y, a, anchor='lt')
    slot_y = lambda j: y + 60 + (2 - j) * 112  # j=0 在最下面
    for j in range(3):
        paste(img, stack_empty_tile(), x, slot_y(j), a, anchor='lt')
    live = [it for it in stack_items(t) if it[2] is None or t < it[2] + 0.4]
    for j, (k, tin, tout) in enumerate(live):
        p_in = ease_out(prog(t, tin + 0.15, 0.4))
        p_out = ease_out(prog(t, tout, 0.4)) if tout else 0
        dx = -60 * (1 - p_in) + 90 * p_out
        paste(img, stack_slot_tile(k), x + dx, slot_y(j), a * p_in * (1 - p_out), anchor='lt')
    n = stack_count(t)
    paste(img, rich((('剩余可回退  ', SUB), (str(n), PINK if n else SUB), (' 次', SUB)), 32), x, y + 60 + 3 * 112 + 8, a, anchor='lt')


def scene4(img, t):
    a = scene_alpha(t, 20, 36)
    gx = 250
    trans = [(21.0, 0, 1), (22.5, 1, 2), (24.0, 2, 3), (27.0, 3, 2), (28.5, 2, 1), (30.0, 1, 0)]
    draw_feed(img, t, gx, 0, trans, a)
    bx = gx + GRID_W + 28
    tw, th = draw_button(img, 'roll', bx, GY, t, S4_ROLL, a)
    ry = GY + th + 16
    p = back_out(prog(t, 20.4, 0.5))
    rw, rh = button_tile('revert').size
    if t >= 20.4:
        sc = p if p < 1 else 1
        tile = button_tile('revert')
        dim = stack_count(t) == 0
        if sc < 1:
            paste(img, tile, bx + rw / 2, ry + rh / 2, a * (0.38 if dim else 1), scale=max(0.01, sc))
        else:
            draw_button(img, 'revert', bx, ry, t, S4_REV, a, dim=dim)
        # 新按钮的指示标签
        pn = min(ease_out(prog(t, 20.6, 0.3)), 1 - prog(t, 25.6, 0.3))
        paste(img, pill('NEW', PINK, 22), bx + rw + 46, ry + 22, a * pn)
    draw_stack(img, t, 1430, GY - 8, a)
    k1, _, stable = card_state(t, 1, 0, trans)
    if t >= 30.4 and k1 == 0 and stable:
        draw_highlight(img, gx, 1, '找回来了！', PINK, ease_out(prog(t, 30.6, 0.4)), a)
    caption(img, t, [
        (20.3, 23.9, (('装上 ', FG), ('BiLiRevert', PINK), ('，「换一换」下方多出一个', FG), ('「回退」', PINK))),
        (24.0, 26.4, (('每次刷新，自动记住', FG), ('上一组推荐', BLUE))),
        (26.5, 30.4, (('点「回退」，一组一组', FG), ('换回去', PINK))),
        (30.5, 35.8, (('最多回退 ', FG), ('3', PINK), (' 次，首屏那一组也能找回', FG))),
    ], a=a)
    roll_c = (bx + tw / 2 + 6, GY + th / 2 + 10)
    rev_c = (bx + rw / 2 + 6, ry + rh / 2 + 8)
    draw_cursor(img, t, [(20, 1300, 1000), (20.4, 1300, 1000), (20.8, *roll_c), (25.3, *roll_c), (26.4, *rev_c), (31.2, *rev_c), (32.6, 1250, 980)],
                S4_ROLL + S4_REV, a)


# ───────────────────────── 场景 5：功能一览 36–42s ─────────────────────────
FEATURES = [
    ('01', '最多回退 3 次', '连续回退，层层找回'),
    ('02', '首屏也能回', '最初那组推荐同样可恢复'),
    ('03', '原生外观', '与「换一换」按钮风格一致'),
    ('04', '轻量无感', '无需权限 · 不上传任何数据'),
]


@functools.lru_cache(None)
def feature_tile(i):
    num, title, desc = FEATURES[i]
    w, h = 380, 300
    im, d = ss_canvas(w, h, 2)
    d.rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=40, fill=(30, 33, 40, 255), outline=(62, 66, 76, 255), width=3)
    d.rounded_rectangle([80, 236, 160, 246], radius=5, fill=(PINK if i % 2 == 0 else BLUE) + (255,))
    im = ss_done(im, w, h)
    for tile, y in ((T(num, 64, PINK if i % 2 == 0 else BLUE), 36), (T(title, 42, FG), 140), (T(desc, 26, SUB, False), 210)):
        im.paste(tile, (40, y), tile)
    return im


def scene5(img, t):
    a = scene_alpha(t, 36, 42)
    p = ease_out(prog(t, 36.05, 0.4))
    paste(img, T('功能一览', 64, FG), W / 2, 250 - 30 * (1 - p), a * p)
    x0 = (W - (4 * 380 + 3 * 30)) / 2
    for i in range(4):
        p = prog(t, 36.5 + i * BEAT, 0.45)
        paste(img, feature_tile(i), x0 + i * 410 + 190, 580 + 40 * (1 - ease_out(p)), a * min(1, p * 2.5),
              scale=lerp(0.85, 1, back_out(p)) if p < 1 else 1)


# ───────────────────────── 场景 6：引导 42–48s ─────────────────────────
def scene6(img, t):
    a = scene_alpha(t, 42, 48, 0.3, 0.9)
    p = ease_out(prog(t, 42.2, 0.4))
    paste(img, rich((('在 ', FG), ('Greasy Fork', BLUE), (' 搜索', FG)), 50), W / 2, 360 - 20 * (1 - p), a * p)
    # 搜索框
    p = ease_out(prog(t, 42.5, 0.4))
    bw, bh = 900, 120
    im, d = ss_canvas(bw, bh, 2)
    d.rounded_rectangle([0, 0, bw * 2 - 1, bh * 2 - 1], radius=bh, fill=(30, 33, 40, 255), outline=PINK + (255,), width=5)
    d.ellipse([70, 70, 140, 140], outline=SUB + (255,), width=8)
    d.line([(132, 132), (165, 165)], fill=SUB + (255,), width=9)
    box = ss_done(im, bw, bh)
    word = 'BiLiRevert'
    n = int(len(word) * prog(t, 42.9, 1.0))
    typed = T(word[:n] if n else ' ', 64, FG)
    box.paste(typed, (120, (bh - typed.height) // 2), typed)
    if (t * 2) % 1 < 0.5 or n < len(word):  # 光标闪烁
        cx = 120 + (typed.width if n else 0) + 6
        ImageDraw.Draw(box).rectangle([cx, 34, cx + 4, bh - 34], fill=PINK + (255,))
    paste(img, box, W / 2, 520, a * p, scale=lerp(0.94, 1, p))
    p = ease_out(prog(t, 44.4, 0.4))
    paste(img, T('需配合 Tampermonkey 等用户脚本管理器使用', 34, SUB, False), W / 2, 670, a * p)
    p = ease_out(prog(t, 45.2, 0.4))
    paste(img, rich((('觉得好用的话，', FG), ('一键三连', PINK), ('支持一下～', FG)), 46), W / 2, 790 + 20 * (1 - p), a * p)


def render_frame(t):
    img = background(t)
    for t0, t1, fn in ((0, 6, scene1), (6, 14, scene2), (14, 20, scene3), (20, 36, scene4), (36, 42, scene5), (42, 48, scene6)):
        if t0 <= t < t1:
            fn(img, t)
    # 14s 的白闪
    if 14 <= t < 14.5:
        img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.55 * (1 - prog(t, 14, 0.5)) ** 2)
    # 首尾黑场淡入淡出
    k = min(prog(t, 0, 0.4), 1 - prog(t, DUR - 0.6, 0.6))
    if k < 1:
        img = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), img, k)
    return img


# ───────────────────────── 配乐合成 ─────────────────────────
SR = 44100


def synth_music(path):
    n = int(SR * DUR)
    mus = np.zeros((2, n))
    drm = np.zeros((2, n))
    rng = np.random.default_rng(7)

    def tt(d):
        return np.arange(int(d * SR)) / SR

    def add(bus, t0, sig, gl=1.0, gr=None):
        i = int(t0 * SR)
        if i >= n:
            return
        j = min(n, i + len(sig))
        bus[0, i:j] += sig[:j - i] * gl
        bus[1, i:j] += sig[:j - i] * (gl if gr is None else gr)

    mf = lambda m: 440 * 2 ** ((m - 69) / 12)

    def band(x, lo=None, hi=None, width=0.35):
        """频域带通（余弦过渡），用来把噪声限定在合适频段，避免刺耳的极高频"""
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(len(x), 1 / SR)
        g = np.ones_like(f)
        if lo:
            g *= np.clip((np.log2(np.maximum(f, 1) / lo) / width + 1) / 2, 0, 1)
        if hi:
            g *= np.clip((1 - np.log2(np.maximum(f, 1) / hi) / width) / 2, 0, 1)
        return np.fft.irfft(X * g, len(x))

    def noise(d, lo=None, hi=None):
        x = rng.standard_normal(int(d * SR))
        x = band(x, lo, hi)
        return x / (np.std(x) + 1e-9)

    def saw(f, x, K=6, bright=0.6):
        return sum(np.sin(2 * np.pi * f * k * x) / k * math.exp(-k * bright) for k in range(1, K + 1))

    def tri(f, x):
        return sum(((-1) ** ((k - 1) // 2)) * np.sin(2 * np.pi * f * k * x) / (k * k) for k in (1, 3, 5, 7))

    def kick():
        x = tt(.35)
        f = 45 + 110 * np.exp(-x * 32)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 9) * .7

    # 鼓组噪声都限定频段：军鼓 0.8–5k，镲 5–9k（不再用白噪声差分，那会把能量堆在 10k 以上）
    SNARE_NZ = noise(.25, 800, 5000)
    HAT_NZ = [noise(.05, 5000, 9000) for _ in range(4)]
    OHAT_NZ = noise(.18, 5000, 9000)

    def snare():
        x = tt(.25)
        return SNARE_NZ * np.exp(-x * 20) * .09 + np.sin(2 * np.pi * 185 * x) * np.exp(-x * 30) * .3

    def hat(op=False):
        if op:
            x = tt(.18)
            return OHAT_NZ * np.exp(-x * 24) * .03
        x = tt(.05)
        return HAT_NZ[rng.integers(4)] * np.exp(-x * 80) * .04

    def crash(d=2.0):
        x = tt(d)
        return noise(d, 3000, 8000) * np.exp(-x * 3.0) * .035

    def blip(f=1200, d=.06, v=.05):
        # 柔和的木琴式点击：基频 + 弱二次泛音，起音 2ms 避免爆音
        x = tt(d)
        env = np.minimum(1, x / .002) * np.exp(-x * 55)
        return (np.sin(2 * np.pi * f * x) + .25 * np.sin(4 * np.pi * f * x)) * env * v

    # I–V–vi–IV（C G Am F），声部就近连接
    prog_ = [(36, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]
    kicks = []
    for bar in range(21):
        t0 = bar * 2.0
        root, ch = prog_[bar % 4]
        # pad
        x = tt(2.1)
        env = np.minimum(1, x / .25) * np.minimum(1, (2.1 - x) / .3)
        for m in ch:  # 失谐量很小，只留一点宽度，不产生可闻的"摇晃"
            add(mus, t0, saw(mf(m) * 0.9995, x) * env * .03, 1.0, 0.6)
            add(mus, t0, saw(mf(m) * 1.0005, x) * env * .03, 0.6, 1.0)
        # 铺底加根音（低八度），让转位和弦也有稳定的落脚点
        add(mus, t0, saw(mf(root + 12), x, 4, .9) * env * .035)
        # 前 14 秒再垫一层柔和的正弦低音，调性更明确
        if t0 < 14:
            add(mus, t0, np.sin(2 * np.pi * mf(root) * x) * env * (.10 if t0 < 6 else .06))
        # 琶音：前段 8 分音符、主歌后 16 分；严格限制在本小节 2 秒内，不拖进下一个和弦
        arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12]
        g = .05 if t0 < 6 else .07
        steps = 8 if t0 < 14 else 16
        for s in range(steps):
            ts = t0 + s * 2.0 / steps
            m = arp[s % 4] + (12 if (s // 4) % 2 and t0 >= 14 else 0)
            x = tt(.3)
            sig = tri(mf(m), x) * np.exp(-x * 11)
            add(mus, ts, sig * g)
            for dly, gain, gl, gr in ((.375, .3, .2, 1.0), (.75, .15, 1.0, .2)):  # 乒乓延迟
                if ts + dly < t0 + 2.0:  # 回声不跨进下一个和弦
                    add(mus, ts + dly, sig * g * gain, gl, gr)
        # 贝斯（8 分）
        if t0 >= 6:
            gb = .14 if t0 < 14 else .2
            for s in range(8):
                m = root + (12 if s % 4 == 3 else 0)
                x = tt(.24)
                env = np.minimum(1, x / .005) * np.exp(-x * 5)
                add(mus, t0 + s * BEAT / 2, (saw(mf(m), x, 5, .8) + .8 * np.sin(2 * np.pi * mf(m) / 2 * x)) * env * gb)
        # 鼓
        for b in range(4):
            tb = t0 + b * BEAT
            if 14 <= tb < 42:
                add(drm, tb, kick()); kicks.append(tb)
                if b % 2:
                    add(drm, tb, snare())
                add(drm, tb, hat(), .8, 1.0)
                add(drm, tb + BEAT / 2, hat(True), 1.0, .8)
            elif 6 <= tb < 14:
                # 稳定的半速律动：1、3 拍轻底鼓 + 反拍镲，让前段"踩得到地"
                if b % 2 == 0:
                    add(drm, tb, kick() * .5); kicks.append(tb)
                add(drm, tb + BEAT / 2, hat(), .9, 1.0)
    # 12–14s：柔和的噪声渐强（不再用跑调的上滑正弦）+ 轻军鼓滚奏
    x = tt(2.0)
    add(mus, 12, noise(2.0, 400, 3000) * (x / 2) ** 2 * .03)
    for s in range(8):
        add(drm, 13 + s / 8, snare() * (.15 + .35 * s / 8))
    # 14s 冲击 + 42s 收尾
    add(drm, 14, crash(2.5))
    add(drm, 42, crash(3.0)); add(drm, 42, kick()); kicks.append(42)
    x = tt(6.0)
    env = np.minimum(1, x / .05) * np.exp(-x * .45)
    for m in [48, 60, 64, 67, 72]:
        add(mus, 42, saw(mf(m), x) * env * .04)
    for s in range(12):  # 收尾的稀疏琶音
        m = [72, 76, 79, 84][s % 4]
        x = tt(.4)
        add(mus, 42 + s * BEAT / 2, tri(mf(m), x) * np.exp(-x * 9) * .05 * (1 - s / 12), 0.8, 1.0)
    # 与画面同步的音效：点击、卡片弹出、打字
    for c in [10.0] + S4_ROLL + S4_REV:
        add(drm, c, blip(1047, .08, .06))                      # C6
    for i, m in enumerate([76, 79, 83, 88]):                    # 功能卡片弹出：E5 G5 B5 E6
        add(drm, 36.5 + i * BEAT, blip(mf(m), .15, .045))
    for i in range(10):
        add(drm, 42.9 + i * .1, blip(1568, .03, .02))           # 打字声
    # 侧链压缩：鼓点处压低旋律
    duck = np.ones(n)
    for k in kicks:
        i = int(k * SR)
        x = tt(.3)
        j = min(n, i + len(x))
        duck[i:j] *= 1 - .45 * np.exp(-x * 12)[:j - i]
    mix = mus * duck + drm
    # 总线：柔和高频衰减（9k 起缓降，15k 以上切掉），再轻度限幅
    X = np.fft.rfft(mix, axis=1)
    f = np.fft.rfftfreq(n, 1 / SR)
    tilt = 1 / np.sqrt(1 + (f / 9000) ** 2)            # 一阶低通式缓降
    tilt *= np.clip((15000 - f) / 5000, 0, 1)          # 10k→15k 线性收尾
    mix = np.fft.irfft(X * tilt, n, axis=1)
    mix /= np.max(np.abs(mix))
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    mix *= .79  # 峰值约 -2 dB，给 AAC 编码留余量
    fade = np.minimum(1, np.arange(n) / (SR * .3)) * np.minimum(1, (n - np.arange(n)) / (SR * 1.5))
    mix *= fade
    pcm = (mix.T * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ───────────────────────── 主流程 ─────────────────────────
def main():
    os.makedirs(OUT, exist_ok=True)
    args = sys.argv[1:]
    wav = os.path.join(OUT, 'music.wav')
    if args and args[0] == '--preview':
        for s in args[1:]:
            render_frame(float(s)).save(os.path.join(OUT, f'preview_{float(s):05.1f}.png'))
        print('预览已导出到', OUT)
        return
    synth_music(wav)
    print('配乐已生成', wav)
    if args and args[0] == '--audio':
        return
    mp4 = os.path.join(OUT, 'BiLiRevert.mp4')
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    for f in range(total):
        proc.stdin.write(render_frame(f / FPS).tobytes())
        if f % 150 == 0:
            print(f'渲染中 {f}/{total}', flush=True)
    proc.stdin.close()
    proc.wait()
    print('完成：', mp4)


if __name__ == '__main__':
    main()
