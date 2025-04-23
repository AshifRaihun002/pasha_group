# -*- coding: utf-8 -*-
import logging
from odoo import fields, models
from datetime import datetime
_logger = logging.getLogger(__name__)


class AttendanceSyncWizard(models.TransientModel):
    """Transient model to sync attendance"""

    _name = "attendance.sync.wizard"
    _description = "Attendance Sync Wizard"

    from_date = fields.Date()
    to_date = fields.Date()

    def sync_attendance(self):
        from_date = self.from_date or datetime.now().date()
        to_date = self.to_date or from_date
        try:
            _logger.info(f"Attendance sync starting from {from_date} to {to_date}")
            MislAttendance = self.env["misl.attendance"].sudo()
            MislAttendance.sync(from_date=from_date, to_date=to_date)
            Attendances = MislAttendance.search([('date', '>=', from_date), ('date', '<=', to_date)])
            MislAttendance.compute_attendances(attendance_ids=Attendances.ids)
        except Exception as e:
            _logger.warning(f"Attendance sync failed from {from_date} to {to_date}")
            _logger.exception(e)
        finally:
            _logger.info(f"Done attendance sync from {from_date} to {to_date}")
