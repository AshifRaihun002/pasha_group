# -*- coding: utf-8 -*-

import copy
from odoo import models, api


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _get_ait_adjusted_tax_totals(self, base_lines, currency, company, cash_rounding=None):
        """
        Shared helper: produce a tax_totals_summary where AIT taxes are separated
        from the VAT base computation.

        - VAT is calculated on the base as if AIT were not present.
        - AIT amount is injected back as a tax group deducted from the untaxed display.
        - Total remains unchanged.
        """
        AccountTax = self.env['account.tax']

        # Check if any AIT tax exists on any (non-cash-rounding) base line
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

        # ---- Step 1: full tax totals WITH all taxes (to extract AIT amounts) ----
        tax_totals_full = AccountTax._get_tax_totals_summary(
            base_lines=base_lines,
            currency=currency,
            company=company,
            cash_rounding=cash_rounding,
        )

        # ---- Step 2: build FRESH base lines WITHOUT AIT and run full pipeline ----
        # We must NOT mutate the already-processed base_lines (they have tax_details set).
        # Instead, rebuild from scratch using the move's invoice lines.
        base_amls = (
            self.line_ids.filtered(lambda l: l.display_type == 'product')
            if self.id else
            self.invoice_line_ids.filtered(lambda l: l.display_type == 'product')
        )
        base_lines_no_ait = []
        for aml in base_amls:
            bl = self._prepare_product_base_line_for_taxes_computation(aml)
            non_ait = bl['tax_ids'].filtered(lambda t: not t.is_ait_tax)
            bl['tax_ids'] = non_ait
            base_lines_no_ait.append(bl)
        # add EPD lines if any (pass-through, they carry no AIT)
        if self.id:
            epd_amls = self.line_ids.filtered(lambda l: l.display_type == 'epd')
            base_lines_no_ait += [self._prepare_epd_base_line_for_taxes_computation(l) for l in epd_amls]
            cash_rounding_amls = self.line_ids.filtered(
                lambda l: l.display_type == 'rounding' and not l.tax_repartition_line_id
            )
            base_lines_no_ait += [
                self._prepare_cash_rounding_base_line_for_taxes_computation(l) for l in cash_rounding_amls
            ]

        AccountTax._add_tax_details_in_base_lines(base_lines_no_ait, company)
        AccountTax._round_base_lines_tax_details(base_lines_no_ait, company)
        tax_totals_no_ait = AccountTax._get_tax_totals_summary(
            base_lines=base_lines_no_ait,
            currency=currency,
            company=company,
            cash_rounding=cash_rounding,
        )

        # ---- Step 3: collect AIT tax-group dicts from full computation ----
        ait_tax_groups = []
        for subtotal in tax_totals_full.get('subtotals', []):
            for tg in subtotal.get('tax_groups', []):
                involved = AccountTax.browse(tg['involved_tax_ids'])
                if all(t.is_ait_tax for t in involved):
                    ait_tax_groups.append(tg)

        ait_amount_currency = sum(tg['tax_amount_currency'] for tg in ait_tax_groups)
        ait_amount = sum(tg['tax_amount'] for tg in ait_tax_groups)

        if not ait_tax_groups:
            return tax_totals_full

        # ---- Step 4: build adjusted summary ----
        result = copy.deepcopy(tax_totals_no_ait)

        result['base_amount_currency'] = tax_totals_no_ait['base_amount_currency'] - ait_amount_currency
        result['base_amount'] = tax_totals_no_ait['base_amount'] - ait_amount

        result['tax_amount_currency'] = tax_totals_no_ait['tax_amount_currency'] + ait_amount_currency
        result['tax_amount'] = tax_totals_no_ait['tax_amount'] + ait_amount

        result['total_amount_currency'] = tax_totals_no_ait.get('total_amount_currency', 0.0)
        result['total_amount'] = tax_totals_no_ait.get('total_amount', 0.0)

        for subtotal in result.get('subtotals', []):
            subtotal['base_amount_currency'] -= ait_amount_currency
            subtotal['base_amount'] -= ait_amount
            subtotal['tax_amount_currency'] += ait_amount_currency
            subtotal['tax_amount'] += ait_amount
            for ait_tg in ait_tax_groups:
                subtotal['tax_groups'].append(dict(ait_tg))

        result['has_tax_groups'] = True
        return result

    @api.depends_context('lang')
    @api.depends(
        'invoice_line_ids.currency_rate',
        'invoice_line_ids.tax_base_amount',
        'invoice_line_ids.tax_line_id',
        'invoice_line_ids.price_total',
        'invoice_line_ids.price_subtotal',
        'invoice_payment_term_id',
        'partner_id',
        'currency_id',
    )
    def _compute_tax_totals(self):
        """
        Override to apply AIT adjustment on invoice tax totals widget.
        Non-invoice moves fall through to super().
        """
        # Split: invoices vs non-invoices
        invoice_moves = self.filtered(lambda m: m.is_invoice(include_receipts=True))
        other_moves = self - invoice_moves

        if other_moves:
            super(AccountMove, other_moves)._compute_tax_totals()

        for move in invoice_moves:
            base_lines, _tax_lines = move._get_rounded_base_and_tax_lines()
            move.tax_totals = move._get_ait_adjusted_tax_totals(
                base_lines=base_lines,
                currency=move.currency_id,
                company=move.company_id,
                cash_rounding=move.invoice_cash_rounding_id,
            )
            move.tax_totals['display_in_company_currency'] = (
                move.company_id.display_invoice_tax_company_currency
                and move.company_currency_id != move.currency_id
                and move.tax_totals['has_tax_groups']
                and move.is_sale_document(include_receipts=True)
            )


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    @api.depends('quantity', 'discount', 'price_unit', 'tax_ids', 'currency_id')
    def _compute_totals(self):
        """
        Override to show AIT-adjusted Subtotal on invoice product lines ONLY.
        - Lines without AIT, non-invoice lines, non-product lines → super() (bdfp_vds_tds → core).
        - Invoice product lines WITH AIT → same pipeline as the summary widget.
        """
        AccountTax = self.env['account.tax']

        ait_invoice_lines = self.filtered(
            lambda l: l.display_type in ('product', 'cogs')
            and l.move_id.is_invoice(include_receipts=True)
            and l.tax_ids.filtered(lambda t: t.is_ait_tax)
        )
        other_lines = self - ait_invoice_lines

        # Delegate everything else to super() chain (bdfp_vds_tds → core Odoo)
        if other_lines:
            super(AccountMoveLine, other_lines)._compute_totals()

        # AIT invoice lines: mirror exact pipeline of sale_order_line._compute_amount
        for line in ait_invoice_lines:
            non_ait_taxes = line.tax_ids.filtered(lambda t: not t.is_ait_tax)
            company = line.company_id or self.env.company
            currency = line.currency_id or company.currency_id

            # Step 1: full computation → AIT amount via tax_totals_summary
            bl_full = line.move_id._prepare_product_base_line_for_taxes_computation(line)
            AccountTax._add_tax_details_in_base_lines([bl_full], company)
            AccountTax._round_base_lines_tax_details([bl_full], company)
            tt_full = AccountTax._get_tax_totals_summary(
                base_lines=[bl_full],
                currency=currency,
                company=company,
            )
            ait_amount_currency = 0.0
            for subtotal in tt_full.get('subtotals', []):
                for tg in subtotal.get('tax_groups', []):
                    involved = AccountTax.browse(tg['involved_tax_ids'])
                    if all(t.is_ait_tax for t in involved):
                        ait_amount_currency += tg['tax_amount_currency']

            # Step 2: no-AIT computation → VAT-only base_amount_currency
            bl_no_ait = line.move_id._prepare_product_base_line_for_taxes_computation(line)
            bl_no_ait['tax_ids'] = non_ait_taxes
            AccountTax._add_tax_details_in_base_lines([bl_no_ait], company)
            AccountTax._round_base_lines_tax_details([bl_no_ait], company)
            tt_no_ait = AccountTax._get_tax_totals_summary(
                base_lines=[bl_no_ait],
                currency=currency,
                company=company,
            )

            # Subtotal = no_ait_base − ait_amount  (matches summary's Untaxed Amount)
            line.price_subtotal = tt_no_ait['base_amount_currency'] - ait_amount_currency
            line.price_total = tt_no_ait['total_amount_currency']



