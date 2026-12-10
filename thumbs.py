# -*- coding: utf-8 -*-
"""صور مصغّرة لبطاقات القوائم — تخفيف وزن الصفحة على الموبايل."""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "img")
OUT = os.path.join(SRC, "t")
W, H = 600, 338


def build_all():
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for f in os.listdir(SRC):
        if not f.lower().endswith(".jpg"):
            continue
        src = os.path.join(SRC, f)
        dst = os.path.join(OUT, f)
        try:
            if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
                continue
            im = Image.open(src).convert("RGB")
            im = im.resize((W, H), Image.LANCZOS)
            im.save(dst, "JPEG", quality=72, optimize=True, progressive=True)
            n += 1
        except Exception:
            continue
    return n
