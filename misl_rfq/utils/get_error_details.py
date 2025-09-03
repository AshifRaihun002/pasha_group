# -*- coding: utf-8 -*-
import sys, os
from odoo.exceptions import ValidationError


def raise_detailed_error(e: Exception):
    """Raise a ValueError with detailed error location and message."""
    exc_type, exc_obj, exc_tb = sys.exc_info()
    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
    line_no = exc_tb.tb_lineno
    raise ValidationError(f"Error: {exc_type.__name__} in {fname} at line {line_no} → {e}")
