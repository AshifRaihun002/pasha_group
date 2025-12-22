from datetime import timedelta, datetime

from odoo import models, fields, api, exceptions, _
from odoo.exceptions import UserError, ValidationError


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    def action_apply_leave_portal(self):
        """ Allow portal users to submit leave requests """
        if self.env.user.has_group('leave_portal_management.group_leave_portal_user'):
            self.state = 'confirm'  # Auto-submit leave request for approval

    # @api.model
    # def get_leave_summary(self):
    #     leave_data = []
    #     leaves = self.env['hr.leave.type'].search([])
    #     for leave in leaves:
    #         used_leaves = self.env['hr.leave'].search_count(
    #             [('holiday_status_id', '=', leave.id), ('state', '=', 'validate')])
    #         leave_data.append({
    #             'name': leave.name,
    #             'used': used_leaves
    #         })
    #     return leave_data

    # @api.constrains('date_from', 'date_to', 'employee_id')
    # def _check_date(self):
    #     res = super(HrLeave, self)._check_date()
    #     print("**********************************")
    #
    #
    # def create(self):
    #     res = super(HrLeave,self).create()
    #     return res
