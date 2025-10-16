from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ProductionPlanningReportWizard(models.TransientModel):
    _name = 'production.planning.report.wizard'
    _description = 'Production Planning Report Wizard'

    company_id = fields.Many2one("res.company", string="Company", required=True, default=lambda self: self.env.company)
    date_from = fields.Date(string='From Date', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)
    product_ids = fields.Many2many('product.product', string='Products')
    plan_ids = fields.Many2many('so.production.planning', string='Plans',
                                domain="[('plan_start_date', '>=', date_from), ('plan_end_date', '<=', date_to)]")

    def action_print_report(self):
        self.ensure_one()

        # Check if there are any records before generating report
        domain = self._get_domain()
        plans = self.env['so.production.planning'].search(domain)

        if not plans:
            raise UserError(
                _("No production plans found for the selected criteria. Please adjust your filters and try again."))

        return {
            'type': 'ir.actions.report',
            'report_name': 'pasha_production_report.report_production_planning',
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
        if self.date_from:
            domain.append(('plan_start_date', '>=', self.date_from))
        if self.date_to:
            domain.append(('plan_end_date', '<=', self.date_to))
        if self.product_ids:
            domain.append(('planned_product_ids.product_id', 'in', self.product_ids.ids))
        if self.plan_ids:
            domain.append(('id', 'in', self.plan_ids.ids))
        return domain