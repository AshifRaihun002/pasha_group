from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DailyProductionReportWizard(models.TransientModel):
    _name = 'daily.production.report.wizard'
    _description = 'Daily Production Report Wizard'

    company_id = fields.Many2one("res.company", string="Company", required=True, default=lambda self: self.env.company)
    date_from = fields.Date(string='From Date',  default=fields.Date.today)
    date_to = fields.Date(string='To Date', default=fields.Date.today)
    plan_ids = fields.Many2many('so.production.planning', string='Plans',  domain="[('company_id', '=', company_id)]")
    product_ids = fields.Many2many('product.product', string='Products')

    def action_print_report(self):
        self.ensure_one()
        # Check if there's any data before generating report
        domain = self._get_domain()
        mos = self.env['mrp.production'].search(domain)

        has_data = False
        for mo in mos:
            for daily_line in mo.daily_production_ids:
                if self.date_from and daily_line.date < self.date_from:
                    continue
                if self.date_to and daily_line.date > self.date_to:
                    continue
                has_data = True
                break
            if has_data:
                break

        if not has_data:
            raise UserError(_("No production data found for the selected criteria."))

        return {
            'type': 'ir.actions.report',
            'report_name': 'pasha_production_report.report_daily_production',
            'report_type': 'qweb-pdf',
            'data': {
                'wizard_data': self.read()[0],
                'plan_ids': self.plan_ids.ids,
                'product_ids': self.product_ids.ids,
                'date_from': self.date_from,
                'date_to': self.date_to,
                'company_id': self.company_id.id
            },
            'context': self.env.context
        }

    def _get_domain(self):
        domain = [('company_id', '=', self.company_id.id)]

        if self.product_ids:
            domain.append(('product_id', 'in', self.product_ids.ids))
        if self.plan_ids:
            domain.append(('so_planning_id', 'in', self.plan_ids.ids))
        return domain