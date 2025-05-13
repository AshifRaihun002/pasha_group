from odoo import models, fields, api
from datetime import datetime


class InheritHrEmployee(models.Model):
    _inherit = 'hr.employee'

    pf_id = fields.One2many('provident.fund', 'employee_id', string='PF', readonly=True)

    previous_pf = fields.Float(string='Previous Accumulation', compute='_compute_previous_accumulation', readonly=True)
    company_contribution = fields.Float(string='Company Contribution', compute='_compute_company_contribution', readonly=True)
    total_pf_till_date = fields.Float(string='Total Amount (Till Date)', compute='_compute_total_pf', readonly=True,)


    grade_id = fields.Many2one('hr.employee.grade', string="Grade")
    mobile_bill = fields.Float(string="Mobile Bill")


    @api.onchange('grade_id')
    def get_mobile_bill(self):
        self.mobile_bill = self.grade_id.mobile_bill

    def count_months(self, payslip_date, contract_start_date):
        if payslip_date and contract_start_date:
            return ((payslip_date.year - contract_start_date.year) * 12 +
                    (payslip_date.month - contract_start_date.month))


    @api.depends('pf_id')
    def _compute_previous_accumulation(self):
        total_pf = 0
        for rec in self:
            pf_of_employee = self.env['provident.fund'].sudo().search([('employee_id', '=', rec.id), ('state', '=', 'confirm')])
            for item in pf_of_employee:
                total_pf = total_pf + item.monthly_deduction
            rec.sudo().previous_pf = total_pf
            
        self._compute_company_contribution()


    def _compute_company_contribution(self):
        for rec in self:
            rec = rec.sudo()
            job_duration = 0.0
            percentages = []
            if rec.job_status == 'permanent' and rec.contract_id and rec.contract_id.state == 'open':
                job_duration = self.count_months(datetime.today(), rec.contract_id.date_start)

            elif rec.job_status in ['terminate', 'resign'] and rec.contract_id:
                if rec.contract_id.date_end:
                    job_duration = self.count_months(rec.contract_id.date_end, rec.contract_id.date_start)
            else:
                    job_duration = 0.0

            pf_config_id = rec.contract_id.pf_config_id

            if job_duration:
                if job_duration > 0 and pf_config_id:
                    for lines in pf_config_id.slab_ids:
                        if lines.from_month <= job_duration <= lines.to_month:
                            percentages.append(lines.percentage)

                        else:
                            if lines.from_month <= job_duration and lines.continued:
                                percentages.append(lines.percentage)

                    percentage = sorted(percentages)[0] if percentages else 0.0
                    rec.company_contribution = round(rec.previous_pf * (percentage / 100))
        self._compute_total_pf()

    @api.depends("previous_pf", "company_contribution")
    def _compute_total_pf(self):
        for rec in self:
            rec.sudo().total_pf_till_date = rec.sudo().previous_pf + rec.sudo().company_contribution
