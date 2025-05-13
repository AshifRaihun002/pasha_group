from dateutil.relativedelta import relativedelta
from datetime import date, timedelta, datetime
from odoo import models, fields, api, exceptions, _
from odoo.exceptions import UserError, ValidationError


class EvlOvertime(models.Model):
    _name = "misl.overtime"
    _order = "id desc"


    _inherit = ['mail.thread.main.attachment', 'mail.activity.mixin', 'resource.mixin', 'avatar.mixin']


    name = fields.Char(string=u'Name', copy=False, default=lambda self: self.env['ir.sequence'].next_by_code('misl.overtime'))
    date_requested = fields.Datetime(string='Request Date',default=fields.Datetime.now)
    company_id = fields.Many2one('res.company', string="Company")
    employee_id = fields.Many2one('hr.employee', string="Employee")
    contract_id = fields.Many2one('hr.contract', related="employee_id.contract_id", string="Contract")
    department_id = fields.Many2one('hr.department', related="employee_id.department_id", string="Department")
    emp_id = fields.Char(related="employee_id.emp_id", string="Employee ID")
    from_time = fields.Datetime(string="From Time")
    to_time = fields.Datetime(string="To Time")
    note = fields.Text(string="Remarks")


    @api.onchange('company_id')
    def set_employee_domain(self):
        domain = []
        if not self.company_id:
            domain="['|', ('contract_id.state', '=', 'open'), ('company_id', '=', False)]"

        elif self.company_id:
            domain="[('contract_id.state', '=', 'open'), ('company_id', '=', company_id)]"
      
        else:
            domain="[('contract_id.state', '=', 'open')]"

        
        return {'domain':{'employee_id':domain}}

# class InheritMislAttendance(models.Model):
#     _inherit = "misl.attendance"
#
#     overtime_approve = fields.Boolean(string="Approved OT", default=False)
#
#     def approve_ot(self):
#         for record in self:
#             if record.overtime > 0:  # Ensure there's overtime before approving
#                 record.overtime_approve = True

