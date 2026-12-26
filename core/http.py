"""ردود مشتركة"""
from flask import jsonify

def bad(msg, code=400):
    return jsonify(error=msg), code


def digits(text):
    """يحول الأرقام العربية والفارسية لإنجليزية."""
    return text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2))
