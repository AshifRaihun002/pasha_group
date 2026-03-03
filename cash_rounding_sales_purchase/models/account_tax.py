# -*- coding: utf-8 -*-

from odoo import models, fields


class AccountTax(models.Model):
    _inherit = 'account.tax'

    is_ait_tax = fields.Boolean(
        string='Is AIT Tax',
        default=False,
        help="If checked, this tax is treated as Advance Income Tax (AIT). "
             "AIT is a withholding tax deducted from the payment. "
             "It is displayed as a deduction from the untaxed amount, "
             "and does not affect the base used to compute other taxes (e.g. VAT).",
    )


