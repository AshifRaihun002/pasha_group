from odoo import models, fields, api
from odoo.tools import date_utils
from datetime import datetime


class CostingPrintReportWizard(models.TransientModel):
    _name = 'costing.print.report.wizard'
    _description = 'Costing Print Report Wizard'


    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customers',
    )
    project_id = fields.Many2one("project.project", string="Project")
    budget_id = fields.Many2one("budget.management", string="Budget")

    date_from = fields.Date(string='From Date')
    date_to = fields.Date(string='To Date')

    def action_print_costing_report(self):
        self.ensure_one()

        domain = [('company_id', '=', self.company_id.id)]
        if self.project_id:
            domain.append(('project_id', '=', self.project_id.id))
        if self.budget_id:
            domain.append(('id', '=', self.budget_id.id))

        # if self.date_from:
        #     domain.append(('date_planned_start', '>=', self.date_from))
        # if self.date_to:
        #     domain.append(('date_planned_start', '<=', self.date_to))

        budget = self.env['budget.management'].search(domain)


    def action_print_costing_vs_actual_report(self):
        self.ensure_one()
        pass


