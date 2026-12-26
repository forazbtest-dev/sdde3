"""فحص صور التحويل. بيمنع التكرار ويحذّر من التعديل، لكنه ما يقدرش يثبت إن الصورة حقيقية."""
import hashlib
import io

from PIL import Image

Image.MAX_IMAGE_PIXELS = 25_000_000
EDITORS = ("photoshop", "picsart", "snapseed", "canva", "gimp", "lightroom", "pixlr", "meitu")


def inspect(c, img, order_id=0):
    """ترجع (بصمة الصورة، تحذيرات) أو ترفع ValueError برسالة للمستخدم."""
    try:
        im = Image.open(io.BytesIO(img))
        im.load()
        meta = (str(im.info) + str(dict(im.getexif()))).lower()
        rgb = im.convert("RGB")
    except Exception:
        raise ValueError("الصورة تالفة أو مش مدعومة")
    if min(rgb.size) < 250:
        raise ValueError("الصورة صغيرة أوي، ارفع صورة التحويل كاملة")
    # بصمة البكسلات نفسها، فتغيير اسم الملف أو بياناته مش بيخبي التكرار
    pix = hashlib.sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()
    if (c.execute("SELECT 1 FROM operations WHERE pix=?", (pix,)).fetchone() or
            c.execute("SELECT 1 FROM web_orders WHERE pix=? AND id!=? AND status!='cancelled'", (pix, order_id)).fetchone()):
        raise ValueError("الصورة دي اتستخدمت قبل كده")
    flags = "الصورة فيها أثر برنامج تعديل" if any(e in meta for e in EDITORS) else ""
    return pix, flags
