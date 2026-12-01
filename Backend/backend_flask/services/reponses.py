# -*- coding: utf-8 -*-
"""
reponses.py
Format uniforme des reponses d'erreur JSON.
"""

from flask import jsonify


def reponse_erreur(code_http, code, message):
    """Construit une reponse d'erreur JSON uniforme."""
    return jsonify({"status": "error", "error_code": code,
                    "message": message}), code_http