import datetime
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.tools.float_utils import float_round


class InheritHrEmployeeBase(models.AbstractModel):
    _inherit = "hr.employee.base"

    leave_manager_id = fields.Many2one(
        'res.users', string='Leave', store=True, readonly=False,
        help='Select the user responsible for approving "Leave" of this employee.\n'
             'If empty, the approval is done by an Administrator or Approver (determined in settings/users).')

    current_leave_state = fields.Selection(
        selection_add=[("validate2", "Awaiting Second Approval")])

    @api.model_create_multi
    def create(self, vals_list):

        for vals in vals_list:
            if vals.get('parent_id', False):
                manager = self.env['hr.employee'].browse(vals['parent_id']).user_id
                approver_group = self.env.ref('hr_holidays.group_hr_holidays_responsible', raise_if_not_found=False)
                if approver_group and manager:
                    approver_group.sudo().write({'users': [(4, manager.id)]})
        return super(InheritHrEmployeeBase, self).create(vals_list)

    def write(self, values):
        if 'parent_id' in values:
            if values['parent_id']:
                manager = self.env['hr.employee'].browse(values['parent_id']).user_id
                approver_group = self.env.ref('hr_holidays.group_hr_holidays_responsible', raise_if_not_found=False)
                if approver_group and manager:
                    approver_group.sudo().write({'users': [(4, manager.id)]})

        res = super(InheritHrEmployeeBase, self).write(values)
        return res


class InheritHrEmployee(models.AbstractModel):
    _inherit = "hr.employee"

    current_leave_id = fields.Many2one(groups="hr.group_hr_user,base.group_user")
    
    def action_time_off_dashboard(self):
        return {
            'name': _('Time Off Dashboard'),
            'type': 'ir.actions.act_window',
            'res_model': 'hr.leave',
            'views': [[self.env.ref('hr_holidays.hr_leave_employee_view_dashboard').id, 'calendar'],
            [self.env.ref('hr_holidays.hr_leave_view_tree').id, 'tree']],
            'domain': [('employee_id', 'in', self.ids)],
            'context': {
                'employee_id': self.ids,
            },
        }

