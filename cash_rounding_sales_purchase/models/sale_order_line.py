# -*- coding: utf-8 -*-

from odoo import models, api


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.depends('product_uom_qty', 'discount', 'price_unit', 'tax_id')
    def _compute_amount(self):
        """
        Override to adjust price_subtotal (Amount column) so it matches
        the summary's 'Untaxed Amount' when AIT taxes are present.

        Mirrors exactly the logic of SaleOrder._get_tax_totals_with_ait_adjustment:
          untaxed = tax_totals_no_ait['base_amount_currency'] - ait_amount_currency

        price_subtotal = untaxed (per-line)
        price_total    = base_amount_no_ait + vat  (same as vat_only total_included)
        price_tax      = price_total - price_subtotal
        """
        AccountTax = self.env['account.tax']
        for line in self:
            ait_taxes = line.tax_id.filtered(lambda t: t.is_ait_tax)

            if not ait_taxes:
                # No AIT — standard behaviour
                base_line = line._prepare_base_line_for_taxes_computation()
                AccountTax._add_tax_details_in_base_line(base_line, line.company_id)
                line.price_subtotal = base_line['tax_details']['raw_total_excluded_currency']
                line.price_total = base_line['tax_details']['raw_total_included_currency']
                line.price_tax = line.price_total - line.price_subtotal
                continue

            non_ait_taxes = line.tax_id - ait_taxes
            company = line.company_id or self.env.company

            # ---- Step 1: full base line with ALL taxes (to get AIT amount via tax_totals) ----
            base_line_full = line._prepare_base_line_for_taxes_computation()
            AccountTax._add_tax_details_in_base_lines([base_line_full], company)
            AccountTax._round_base_lines_tax_details([base_line_full], company)
            tax_totals_full = AccountTax._get_tax_totals_summary(
                base_lines=[base_line_full],
                currency=line.order_id.currency_id or company.currency_id,
                company=company,
            )

            # Collect AIT amount from full tax totals (same as summary logic)
            ait_amount_currency = 0.0
            for subtotal in tax_totals_full.get('subtotals', []):
                for tg in subtotal.get('tax_groups', []):
                    involved_taxes = AccountTax.browse(tg['involved_tax_ids'])
                    if all(t.is_ait_tax for t in involved_taxes):
                        ait_amount_currency += tg['tax_amount_currency']

            # ---- Step 2: base line WITHOUT AIT (to get VAT-only base_amount_currency) ----
            base_line_no_ait = line._prepare_base_line_for_taxes_computation(
                tax_ids=non_ait_taxes,
            )
            AccountTax._add_tax_details_in_base_lines([base_line_no_ait], company)
            AccountTax._round_base_lines_tax_details([base_line_no_ait], company)
            tax_totals_no_ait = AccountTax._get_tax_totals_summary(
                base_lines=[base_line_no_ait],
                currency=line.order_id.currency_id or company.currency_id,
                company=company,
            )

            # price_subtotal = no_ait_base - ait_amount  (identical to summary's Untaxed Amount per line)
            no_ait_base = tax_totals_no_ait['base_amount_currency']
            line.price_subtotal = no_ait_base - ait_amount_currency
            line.price_total = tax_totals_no_ait['total_amount_currency']
            line.price_tax = line.price_total - line.price_subtotal

