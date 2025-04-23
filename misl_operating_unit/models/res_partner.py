# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    vat = fields.Char(string="VAT ID")
    tax = fields.Char(string="TAX ID")
    company_type = fields.Selection(selection_add=[("joint_venture", "Joint Venture")])
    is_joint_venture = fields.Boolean(default=False)

    @api.depends("is_company")
    def _compute_company_type(self):
        for partner in self:
            if partner.is_company and partner.is_joint_venture:
                partner.company_type = "joint_venture"
            elif partner.is_company:
                partner.company_type = "company"
            else:
                partner.company_type = "person"

    def _write_company_type(self):
        for partner in self:
            partner.is_joint_venture = partner.company_type == "joint_venture"
            partner.is_company = partner.company_type in ("joint_venture", "company")

    @api.onchange("company_type")
    def onchange_company_type(self):
        self.is_joint_venture = self.company_type == "joint_venture"
        self.is_company = self.company_type in ("joint_venture", "company")
