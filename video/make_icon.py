"""单独导出视频中的 BiLiRevert 图标（粉色圆角方块 + 白色回退箭头）。

用法：python make_icon.py  ->  ../assets/icon-{512,256,128,64,32}.png
"""
import os
from PIL import Image
from make_video import logo_icon

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
os.makedirs(OUT, exist_ok=True)

master = logo_icon(1024)  # 先画 1024px 母版，再缩小，小尺寸也清晰
for size in (512, 256, 128, 64, 32):
    path = os.path.join(OUT, f'icon-{size}.png')
    master.resize((size, size), Image.LANCZOS).save(path, optimize=True)
    print(path)
