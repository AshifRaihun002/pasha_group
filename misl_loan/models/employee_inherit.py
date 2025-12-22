from odoo import fields, models, api, _

class EmployeeInherit(models.Model):
    
    _inherit = "hr.employee"
    _description = "Employee"

    loan_count = fields.Integer(string='Loans', compute='_compute_total_loans')
    
    def _compute_total_loans(self):
        for employee in self:

            count = self.env['misl.loan'].search_count([('employee_id.id', '=', self.id)])
            self.loan_count = count

    def action_view_loans(self):
        return {
            'name': _('Employee Loans'),
            'type': 'ir.actions.act_window',
            'target' : 'current', 
            'view_mode': 'list,form',
            'res_model': 'misl.loan',
            'domain' : [('employee_id.id', '=', self.id)],
            'context':  {}
        }