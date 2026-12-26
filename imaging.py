from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps


def _open(path):
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def _to_bytes(img):
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=90)
    buf.seek(0)
    return buf


def _font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def gray(path):
    img = _open(path).convert("L").convert("RGB")
    return _to_bytes(img)


def thumbnail(path, size=(320, 320)):
    img = _open(path)
    img.thumbnail(size)
    return _to_bytes(img)


def watermark(path, text="@photolab_bot"):
    img = _open(path).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    size = max(18, min(img.size) // 18)
    font = _font(size)
    box = draw.textbbox((0, 0), text, font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    pad = max(12, size // 2)
    x, y = img.width - w - pad, img.height - h - pad
    draw.rectangle((x - 8, y - 6, x + w + 8, y + h + 6), fill=(0, 0, 0, 120))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 220))
    out = Image.alpha_composite(img, overlay).convert("RGB")
    return _to_bytes(out)


def rotate_90(path):
    img = _open(path).rotate(-90, expand=True)
    return _to_bytes(img)