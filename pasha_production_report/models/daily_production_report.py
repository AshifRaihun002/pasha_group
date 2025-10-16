from datetime import datetime, time
from odoo import models, fields

class ProductionPlanningReport(models.AbstractModel):
    _name = 'report.pasha_production_report.report_daily_production'
    _description = 'Production Planning Report'

    def _get_report_values(self, docids=None, data=None):
        # Get data from wizard
        wizard_data = data.get('wizard_data', {}) if data else {}
        plan_ids = data.get('plan_ids', [])
        product_ids = data.get('product_ids', [])
        company_id = data.get('company_id')
        # Convert string dates to date objects
        date_from = fields.Date.to_date(data.get('date_from')) if data.get('date_from') else None
        date_to = fields.Date.to_date(data.get('date_to')) if data.get('date_to') else None

        # Get company record
        company = self.env['res.company'].browse(company_id) if company_id else self.env.company

        # Get plans either from wizard selection or all visible
        if not plan_ids:
            plan_ids = self.env['so.production.planning'].search([('company_id', '=', company.id)]).ids

        # Prepare report data
        report_data = self._prepare_report_data(
            plan_ids=plan_ids,
            product_ids=product_ids,
            date_from=date_from,
            date_to=date_to,
            company_id=company.id
        )

        return {
            'doc_ids': plan_ids,
            'doc_model': 'so.production.planning',
            'docs': self.env['so.production.planning'].browse(plan_ids),
            'report_data': report_data,
            'current_date': fields.Date.context_today(self),
            'wizard_data': wizard_data,
            'company': company,  # Pass company as record, not ID
        }

    def _prepare_report_data(self, plan_ids, product_ids, date_from, date_to, company_id):
        plans = []
        for plan in self.env['so.production.planning'].browse(plan_ids):
            plan_data = {
                'name': plan.name,
                'date': plan.plan_start_date,
                'sale_order': plan.sale_order_id.name,
                'lines': self._get_daily_lines(
                    plan=plan,
                    product_ids=product_ids,
                    date_from=date_from,
                    date_to=date_to
                )
            }
            plans.append(plan_data)
        return plans

    def _get_daily_lines(self, plan, product_ids, date_from, date_to):
        lines = []
        mo_domain = [
            ('so_planning_id', '=', plan.id),
            ('state', '=', 'done'),
        ]
        if product_ids:
            mo_domain += [
                ('product_id', 'in', product_ids)
            ]

        mos = self.env['mrp.production'].search(mo_domain)

        for mo in mos:
            for daily_line in mo.daily_production_ids:
                if date_from and daily_line.date < date_from:
                    continue
                if date_to and daily_line.date > date_to:
                    continue
                line = {
                    'mrp': mo.name,
                    'date': daily_line.date,
                    'quantity': daily_line.quantity,
                    'remarks': daily_line.remarks
                }
                lines.append(line)

        return lines