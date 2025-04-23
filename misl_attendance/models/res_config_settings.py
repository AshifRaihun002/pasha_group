# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    break_between_shifts = fields.Float(
        help="Break between regular shift and double shift when check in optional for second shift"
    )
    # extra_time_to_check_out = fields.float("Extra time to check out")

    def set_values(self):
        res = super(ResConfigSettings, self).set_values()
        ICPSudo = self.env["ir.config_parameter"].sudo()
        ICPSudo.set_param(
            "misl_attendance.break_between_shifts",
            self.break_between_shifts,
        )
        return res

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        ICPSudo = self.env["ir.config_parameter"].sudo()
        break_between_shifts = ICPSudo.get_param("misl_attendance.break_between_shifts")

        res.update(
            {
                "break_between_shifts": break_between_shifts,
            }
        )

        return res
