import logging

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class LateEarlyDeduction(models.Model):
    _name = "late.early.deduction.config"
    _description = "Late Early Deduction Days Configuration"

    late_deduct_days = fields.Integer(
        string="One Payroll Day For Late Check In Days", default=0
    )
    early_deduct_days = fields.Integer(
        string="One Payroll Day For Early Check Out Days", default=0
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        ondelete="cascade",
        index=True,
        default=lambda self: self.env.company,
        required=True
    )
    active = fields.Boolean(default=True)
    _sql_constraints = [
        ("company_id_uniq", "unique (company_id)", "The company must be unique!")
    ]

    @api.constrains("late_deduct_days", "early_deduct_days")
    def _check_deduct_days(self):
        if 0 > self.late_deduct_days > 31 or 0 > self.early_deduct_days < 31:
            raise ValidationError(_("Enter Value Between 0-31 as Payroll Start At"))

    def name_get(self):
        """Get default name."""
        res = [(rec.id, str(rec.company_id.name)) for rec in self]
        return res
