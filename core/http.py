"""ردود مشتركة"""
from flask import jsonify

def bad(msg, code=400):
    return jsonify(error=msg), code
