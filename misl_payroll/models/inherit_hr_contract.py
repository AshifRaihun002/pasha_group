# -*- coding: utf-8 -*-
import time
import babel
from odoo import models, fields, api, tools, _
from datetime import datetime
from odoo.exceptions import ValidationError

class InherithRContract(models.Model):
    _inherit = 'hr.contract'

    pf_config_id = fields.Many2one('pf.config', string='PF Configuration')
    tax_config_id = fields.Many2one('tax.config', string='Tax Configuration')
    vat_amount = fields.Float(string='TAX Amount', tracking=True )

    # @api.depends("wage")
    # def _compute_vat_amount(self):
    #     for vat_data in self:
    #         if vat_data.wage:
    #             if vat_data.wage == 50000:
    #                 vat_data.vat_amount = 417  # Auto-set 417 for exactly 50,000
    #             elif vat_data.wage > 50000:
    #                 if not vat_data.vat_amount or vat_data.vat_amount <= 417:
    #                     vat_data.vat_amount = 417  # Set minimum VAT as 417, but allow user input
    #             else:
    #                 vat_data.vat_amount = 0  # Auto-set 0 for less than 50,000
    #
    # @api.constrains("wage", "vat_amount")
    # def _check_vat_amount(self):
    #     for record in self:
    #         if record.wage > 50000 and (not record.vat_amount or record.vat_amount <= 417):
    #             raise ValidationError("For salaries above 50,000, VAT must be greater than 417!")
