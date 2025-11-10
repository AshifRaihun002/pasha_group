# Copyright 2025 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import math
from odoo import api, models


class AccountTax(models.Model):
    _inherit = "account.tax"

    @api.model
    def _get_tax_totals_summary(self, base_lines, currency, company, cash_rounding=None):
        """
        Override to force all tax amounts to be rounded UP (ceiling) to the nearest integer.
        """
        # Get the standard tax totals from Odoo
        result = super()._get_tax_totals_summary(base_lines, currency, company, cash_rounding=cash_rounding)

        # Apply ceiling to main tax amounts
        if 'tax_amount_currency' in result:
            result['tax_amount_currency'] = math.ceil(result['tax_amount_currency'])

        if 'tax_amount' in result:
            result['tax_amount'] = math.ceil(result['tax_amount'])

        # Apply ceiling to tax amounts in subtotals and tax groups
        for subtotal in result.get('subtotals', []):
            if 'tax_amount_currency' in subtotal:
                subtotal['tax_amount_currency'] = math.ceil(subtotal['tax_amount_currency'])

            if 'tax_amount' in subtotal:
                subtotal['tax_amount'] = math.ceil(subtotal['tax_amount'])

            for tax_group in subtotal.get('tax_groups', []):
                if 'tax_amount_currency' in tax_group:
                    tax_group['tax_amount_currency'] = math.ceil(tax_group['tax_amount_currency'])

                if 'tax_amount' in tax_group:
                    tax_group['tax_amount'] = math.ceil(tax_group['tax_amount'])

        return result
