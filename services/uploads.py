"""الصور والـ QR"""
import io
from PIL import Image, ImageOps
from flask import Response
from flask import abort
from flask import request
from database import db

def sniff(b):
    if b.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if b.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "image/webp"


def read_image(field):
    up = request.files.get(field)
    img = up.read() if up and up.filename else None
    return (img, sniff(img)) if img else (None, None)


def qr_response(wid):
    r = db().execute("SELECT qr,qr_type FROM wallets WHERE id=?", (wid,)).fetchone()
    if not r or r["qr"] is None:
        abort(404)
    return Response(r["qr"], mimetype=r["qr_type"])


def shrink(img, kind):
    """يصغر صور الكاميرا الكبيرة قبل الحفظ عشان القاعدة ما تتقلش."""
    if not img or len(img) < 600_000:
        return img, kind
    im = Image.open(io.BytesIO(img))
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((1600, 1600))
    out = io.BytesIO()
    im.save(out, "JPEG", quality=85)
    return out.getvalue(), "image/jpeg"
