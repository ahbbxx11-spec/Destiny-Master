#!/usr/bin/env python3
"""把白底水彩插画转为透明 PNG（白色→透明，保留水彩半透明层次），可选裁到画面内容。

用法：python3 white_to_alpha.py 输入.jpg 输出.png [--trim 边距像素]
生图工具只能输出白底 JPEG 时使用；需要 Pillow 与 numpy。
"""

import argparse

import numpy as np
from PIL import Image


def white_to_alpha(src, dst, trim=None):
    rgb = np.asarray(Image.open(src).convert("RGB")).astype(np.float64)
    # 每个像素与白色的最大通道差即不透明度；再反推去白后的颜色，叠回白底与原图一致。
    alpha = (255.0 - rgb).max(axis=2) / 255.0
    alpha[alpha < 0.02] = 0.0  # 压掉 JPEG 白底噪点
    safe = np.where(alpha > 0, alpha, 1.0)[..., None]
    color = np.clip(255.0 - (255.0 - rgb) / safe, 0, 255)
    rgba = np.dstack([color, alpha * 255.0]).round().astype(np.uint8)
    image = Image.fromarray(rgba)
    if trim is not None:
        box = Image.fromarray((alpha > 0.03).astype(np.uint8) * 255).getbbox()
        if box:
            left, top, right, bottom = box
            image = image.crop((max(0, left - trim), max(0, top - trim),
                                min(image.width, right + trim), min(image.height, bottom + trim)))
    image.save(dst)
    return image.size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src")
    parser.add_argument("dst")
    parser.add_argument("--trim", type=int, default=None, help="裁到内容外框并保留的边距像素")
    args = parser.parse_args()
    print(white_to_alpha(args.src, args.dst, args.trim))


if __name__ == "__main__":
    main()
