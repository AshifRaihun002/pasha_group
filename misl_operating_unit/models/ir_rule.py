# -*- coding: utf-8 -*-
from odoo import api, models


class IrRule(models.Model):
    _inherit = "ir.rule"

    @api.model
    def _eval_context(self):
        """Returns a dictionary to use as evaluation context for
        ir.rule domains.
        Note: company_ids contains the ids of the activated companies
        by the user with the switch company menu. These companies are
        filtered and trusted.
        """
        res = super(IrRule, self)._eval_context()
        res["operating_unit_ids"] = self.env.user.allowed_operating_unit_ids
        return res
