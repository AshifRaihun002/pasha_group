# -*- coding: utf-8 -*-

import logging

from odoo import fields, models


_logger = logging.getLogger(__name__)


class MislAttendance(models.Model):
    _inherit = "misl.attendance"

    operating_unit_id = fields.Many2one(
        related="employee_id.operating_unit_id", store=True, index=True
    )

    def sync(
        self,
        from_date=None,
        to_date=None,
        employee_id=None,
        prev_day: int = 7,
        operating_unit: str = "operating_unit_id",
    ):
        return super().sync(
            from_date=from_date,
            to_date=to_date,
            employee_id=employee_id,
            prev_day=prev_day,
            operating_unit=operating_unit,
        )

    # the following function used in leave bridge calculation, module: misl_leave
    def update_or_create_attendance(
        self,
        from_date=None,
        to_date=None,
        employee_id=None,
        prev_day: int = 7,
        operating_unit: str = "operating_unit_id",
    ):
        return super().update_or_create_attendance(
            from_date=from_date,
            to_date=to_date,
            employee_id=employee_id,
            prev_day=prev_day,
            operating_unit=operating_unit,
        )
