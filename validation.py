# validation.py
# التأكد من أي حاجة المستخدم بيكتبها

def to_number(text, name, minimum=0.0):
    """يرجع (الرقم, "") لو صح، أو (None, رسالة الخطأ)."""
    try:
        value = float(str(text).strip())
    except ValueError:
        return None, f"{name}: اكتب رقم صحيح"
    if value != value or value == float("inf"):    # nan أو inf
        return None, f"{name}: اكتب رقم صحيح"
    if value < minimum:
        return None, f"{name}: لازم يكون {minimum:g} على الأقل"
    return round(value, 2), ""


def to_whole(text, name, minimum=0):
    """زي to_number بس للأعداد الصحيحة (الكميات)."""
    try:
        value = int(str(text).strip())
    except ValueError:
        return None, f"{name}: اكتب عدد صحيح"
    if value < minimum:
        return None, f"{name}: لازم يكون {minimum} على الأقل"
    return value, ""


def check_text(text, name):
    if not str(text).strip():
        return f"{name} مطلوب"
    return ""


def check_phone(text):
    text = str(text).strip()
    if not text.isdigit() or len(text) < 8:
        return "رقم الهاتف لازم أرقام بس (8 على الأقل)"
    return ""
