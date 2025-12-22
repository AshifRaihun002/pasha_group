from odoo import api, fields, models, tools, _
from odoo.osv import expression


class InheritLeaveReport(models.Model):
    _inherit = "hr.leave.report"
    _description = "Leave Report"

    @api.model
    def action_time_off_analysis(self):
        res = super(InheritLeaveReport,self).action_time_off_analysis()
        res['name'] = 'Leave Analysis'
        return res



# class InheritLeaveEmployeeTypeReport(models.Model):
#     _inherit = "hr.leave.employee.type.report"
#     _description = 'Leave Summary / Report'

#     @api.model
#     def action_time_off_analysis(self):
#         res = super(InheritLeaveReport,self).action_time_off_analysis()
#         res['name'] = 'Leave Analysis'
#         return res


