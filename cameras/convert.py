import sys
from pathlib import Path
from PIL import Image

chars = "@MN0Q8KA4VfivJ=*+:'. "

def convert(path: str | Path, width: int, height: int) -> str:
    with Image.open(path) as img:
        gray = img.convert("L")
        gray = gray.resize((width, height), Image.Resampling.LANCZOS)

    pixels = gray.tobytes()
    scale = (len(chars) - 1) / 255

    lines = []
    for start in range(0, len(pixels), width):
        row = pixels[start:start + width]
        lines.append("".join(chars[round(pixel * scale)] for pixel in row))

    return "\n".join(lines) + "\n"

def check_photos():
    print()
