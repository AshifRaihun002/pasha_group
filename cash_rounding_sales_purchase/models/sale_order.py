# -*- coding: utf-8 -*-

import copy
from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    cash_rounding_id = fields.Many2one(
        comodel_name='account.cash.rounding',
        string='Cash Rounding Method',
        help='Defines the smallest coinage of the currency that can be used to pay by cash.',
        readonly=False,
        default=lambda self: self.env['account.cash.rounding'].search([('rounding', '>', 0)], limit=1),
    )

    def _prepare_base_lines_without_ait(self, base_lines):
        """
        Return a copy of base_lines with AIT taxes removed from each line's tax_ids.
        This is used to compute VAT on the original base (as if AIT was not included).
        """
        result = []
        for bl in base_lines:
            non_ait_taxes = bl['tax_ids'].filtered(lambda t: not t.is_ait_tax)
            if non_ait_taxes != bl['tax_ids']:
                # Has AIT taxes — clone the dict and replace tax_ids
                new_bl = dict(bl)
                new_bl['tax_ids'] = non_ait_taxes
                result.append(new_bl)
            else:
                result.append(bl)
        return result

    def _get_tax_totals_with_ait_adjustment(self, base_lines, currency, company, cash_rounding=None):
        """
        Compute tax totals with AIT adjustment:
        - VAT is computed on the base EXCLUDING AIT impact (same base as if AIT wasn't there)
        - AIT amount is shown separately as a deduction from the untaxed amount
        - Total remains unchanged
        """
        AccountTax = self.env['account.tax']

        # Check if any AIT tax is present in any base line
        has_ait = any(
            bl.get('tax_ids') and bl['tax_ids'].filtered(lambda t: t.is_ait_tax)
            for bl in base_lines
            if bl.get('special_type') not in ('cash_rounding',)
        )

        if not has_ait:
            return AccountTax._get_tax_totals_summary(
                base_lines=base_lines,
                currency=currency,
                company=company,
                cash_rounding=cash_rounding,
            )

        # ----- Step 1: compute tax totals WITHOUT AIT to get correct VAT base/amount -----
        base_lines_no_ait = self._prepare_base_lines_without_ait(base_lines)
        AccountTax._add_tax_details_in_base_lines(base_lines_no_ait, company)
        AccountTax._round_base_lines_tax_details(base_lines_no_ait, company)
        tax_totals_no_ait = AccountTax._get_tax_totals_summary(
            base_lines=base_lines_no_ait,
            currency=currency,
            company=company,
            cash_rounding=cash_rounding,
        )

        # ----- Step 2: compute tax totals WITH all taxes to get AIT amounts -----
        tax_totals_full = AccountTax._get_tax_totals_summary(
            base_lines=base_lines,
            currency=currency,
            company=company,
            cash_rounding=cash_rounding,
        )

        # ----- Step 3: collect AIT tax group data from the full computation -----
        ait_tax_groups = []
        for subtotal in tax_totals_full.get('subtotals', []):
            for tg in subtotal.get('tax_groups', []):
                involved_taxes = AccountTax.browse(tg['involved_tax_ids'])
                if all(t.is_ait_tax for t in involved_taxes):
                    ait_tax_groups.append(tg)

        ait_amount_currency = sum(tg['tax_amount_currency'] for tg in ait_tax_groups)
        ait_amount = sum(tg['tax_amount'] for tg in ait_tax_groups)

        if not ait_tax_groups:
            # AIT taxes found but no amounts — just return normal
            return tax_totals_full

        # ----- Step 4: build the adjusted tax_totals_summary -----
        # Start from no-AIT result (correct VAT), then inject AIT group into subtotals
        result = copy.deepcopy(tax_totals_no_ait)

        # Adjust totals: total must include AIT deduction
        # total = base (VAT-only base - AIT deduction) + VAT + AIT
        # We show: base_amount_currency = no_ait_base - ait_amount (display as "Untaxed after AIT deduction")
        result['base_amount_currency'] = tax_totals_no_ait['base_amount_currency'] - ait_amount_currency
        result['base_amount'] = tax_totals_no_ait['base_amount'] - ait_amount

        # tax_amount includes VAT + AIT
        result['tax_amount_currency'] = tax_totals_no_ait['tax_amount_currency'] + ait_amount_currency
        result['tax_amount'] = tax_totals_no_ait['tax_amount'] + ait_amount

        # total_amount = base_display + tax_display = (no_ait_base - ait) + (vat + ait) = no_ait_base + vat = full original total
        result['total_amount_currency'] = tax_totals_no_ait.get('total_amount_currency', 0.0)
        result['total_amount'] = tax_totals_no_ait.get('total_amount', 0.0)

        # Adjust subtotals: reduce the base in each subtotal and inject AIT tax groups
        for subtotal in result.get('subtotals', []):
            subtotal['base_amount_currency'] -= ait_amount_currency
            subtotal['base_amount'] -= ait_amount
            subtotal['tax_amount_currency'] += ait_amount_currency
            subtotal['tax_amount'] += ait_amount
            for ait_tg in ait_tax_groups:
                subtotal['tax_groups'].append(dict(ait_tg))

        result['has_tax_groups'] = True
        return result

    @api.depends('order_line.price_subtotal', 'currency_id', 'company_id', 'payment_term_id', 'cash_rounding_id')
    def _compute_amounts(self):
        """Override to add cash rounding computation and AIT tax adjustment"""
        AccountTax = self.env['account.tax']
        for order in self:
            order_lines = order.order_line.filtered(lambda x: not x.display_type)
            base_lines = [line._prepare_base_line_for_taxes_computation() for line in order_lines]
            base_lines += order._add_base_lines_for_early_payment_discount()
            AccountTax._add_tax_details_in_base_lines(base_lines, order.company_id)
            AccountTax._round_base_lines_tax_details(base_lines, order.company_id)

            tax_totals = order._get_tax_totals_with_ait_adjustment(
                base_lines=base_lines,
                currency=order.currency_id or order.company_id.currency_id,
                company=order.company_id,
                cash_rounding=order.cash_rounding_id,
            )

            order.amount_untaxed = tax_totals['base_amount_currency']
            order.amount_tax = tax_totals['tax_amount_currency']
            order.amount_total = tax_totals['total_amount_currency']

    @api.depends_context('lang')
    @api.depends('order_line.price_subtotal', 'currency_id', 'company_id', 'payment_term_id', 'cash_rounding_id')
    def _compute_tax_totals(self):
        """Override to add cash rounding and AIT tax adjustment to the tax_totals widget"""
        AccountTax = self.env['account.tax']
        for order in self:
            order_lines = order.order_line.filtered(lambda x: not x.display_type)
            base_lines = [line._prepare_base_line_for_taxes_computation() for line in order_lines]
            base_lines += order._add_base_lines_for_early_payment_discount()
            AccountTax._add_tax_details_in_base_lines(base_lines, order.company_id)
            AccountTax._round_base_lines_tax_details(base_lines, order.company_id)

            order.tax_totals = order._get_tax_totals_with_ait_adjustment(
                base_lines=base_lines,
                currency=order.currency_id or order.company_id.currency_id,
                company=order.company_id,
                cash_rounding=order.cash_rounding_id,
            )

    def _prepare_invoice(self):
        """Pass cash rounding to invoice when creating from SO"""
        invoice_vals = super()._prepare_invoice()
        if self.cash_rounding_id:
            invoice_vals['invoice_cash_rounding_id'] = self.cash_rounding_id.id
        return invoice_vals
