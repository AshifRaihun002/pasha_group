# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.tools.misc import formatLang


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    cash_rounding_id = fields.Many2one(
        comodel_name='account.cash.rounding',
        string='Cash Rounding Method',
        help='Defines the smallest coinage of the currency that can be used to pay by cash.',
        readonly=False,
        default=lambda self: self.env['account.cash.rounding'].search([('rounding', '>', 0)], limit=1),
    )

    @api.depends('order_line.price_subtotal', 'order_line.price_tax', 'order_line.price_total', 'cash_rounding_id')
    def _amount_all(self):
        """Override to add cash rounding computation"""
        AccountTax = self.env['account.tax']
        for order in self:
            order_lines = order.order_line.filtered(lambda x: not x.display_type)
            base_lines = [line._prepare_base_line_for_taxes_computation() for line in order_lines]
            AccountTax._add_tax_details_in_base_lines(base_lines, order.company_id)
            AccountTax._round_base_lines_tax_details(base_lines, order.company_id)
            
            # Pass cash_rounding to _get_tax_totals_summary, just like invoices do
            tax_totals = AccountTax._get_tax_totals_summary(
                base_lines=base_lines,
                currency=order.currency_id or order.company_id.currency_id,
                company=order.company_id,
                cash_rounding=order.cash_rounding_id,  # This is the key!
            )
            
            order.amount_untaxed = tax_totals['base_amount_currency']
            order.amount_tax = tax_totals['tax_amount_currency']
            order.amount_total = tax_totals['total_amount_currency']
            order.amount_total_cc = tax_totals['total_amount']

    @api.depends_context('lang')
    @api.depends('order_line.price_subtotal', 'currency_id', 'company_id', 'cash_rounding_id')
    def _compute_tax_totals(self):
        """Override to add cash rounding to tax_totals widget"""
        AccountTax = self.env['account.tax']
        for order in self:
            if not order.company_id:
                order.tax_totals = False
                continue
            order_lines = order.order_line.filtered(lambda x: not x.display_type)
            base_lines = [line._prepare_base_line_for_taxes_computation() for line in order_lines]
            AccountTax._add_tax_details_in_base_lines(base_lines, order.company_id)
            AccountTax._round_base_lines_tax_details(base_lines, order.company_id)
            
            # Pass cash_rounding to tax_totals, just like invoices do
            order.tax_totals = AccountTax._get_tax_totals_summary(
                base_lines=base_lines,
                currency=order.currency_id or order.company_id.currency_id,
                company=order.company_id,
                cash_rounding=order.cash_rounding_id,  # This is the key!
            )
            
            if order.currency_id != order.company_currency_id:
                order.tax_totals['amount_total_cc'] = f"({formatLang(self.env, order.amount_total_cc, currency_obj=self.company_currency_id)})"

    def _prepare_invoice(self):
        """Pass cash rounding to invoice when creating from PO"""
        invoice_vals = super()._prepare_invoice()
        if self.cash_rounding_id:
            invoice_vals['invoice_cash_rounding_id'] = self.cash_rounding_id.id
        return invoice_vals
