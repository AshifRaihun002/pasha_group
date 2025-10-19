from odoo import models, fields, api
from datetime import datetime, time

class LedgerReportWizard(models.TransientModel):
    _name = 'ledger.report.wizard'
    _description = 'Ledger Report Wizard'

    date_from = fields.Date(string='Start Date', required=True)
    date_to = fields.Date(string='End Date', required=True)
    company_id = fields.Many2one('res.company', string='Company',
                                 default=lambda self: self.env.company,
                                 required=True)

    def get_report_data(self):
        """Prepare the data for the Partner Ledger Report."""
        self.ensure_one()

        # Fetch all active partners with customer or vendor flags
        partners = self.env['res.partner'].search([
            '|',
            ('is_customer', '=', True),
            ('is_vendor', '=', True)
        ])

        customer_data = []
        supplier_data = []

        for partner in partners:
            # Get account move lines for this partner
            aml = self.env['account.move.line'].search([
                ('partner_id', '=', partner.id),
                ('company_id', '=', self.company_id.id),
                ('date', '<=', self.date_to),
            ])

            # Opening balance = all entries before start date
            opening_lines = aml.filtered(lambda l: l.date < self.date_from)
            debit_lines = aml.filtered(lambda l: self.date_from <= l.date <= self.date_to)

            opening_balance = sum(opening_lines.mapped('debit')) - sum(opening_lines.mapped('credit'))
            debit = sum(debit_lines.mapped('debit'))
            credit = sum(debit_lines.mapped('credit'))
            closing_balance = opening_balance + debit - credit

            # Customer section: only show if closing balance < 0
            if partner.is_customer and closing_balance < 0:
                customer_data.append({
                    'name': partner.name,
                    'opening': opening_balance,
                    'debit': debit,
                    'credit': credit,
                    'closing': closing_balance,
                })

            # Supplier section: only show if closing balance > 0
            if partner.is_vendor and closing_balance > 0:
                supplier_data.append({
                    'name': partner.name,
                    'opening': opening_balance,
                    'debit': debit,
                    'credit': credit,
                    'closing': closing_balance,
                })

        # Totals
        total_customer = sum(d['closing'] for d in customer_data)
        total_supplier = sum(d['closing'] for d in supplier_data)

        return {
            'company_name': self.company_id.display_name,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'customers': customer_data,
            'suppliers': supplier_data,
            'total_customer': total_customer,
            'total_supplier': total_supplier,
        }

    def print_report(self):
        return self.env.ref('pasha_ledger_report.ledger_report_action').report_action(self)

