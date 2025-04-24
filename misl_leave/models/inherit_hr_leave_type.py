import logging

from collections import defaultdict

from odoo import api, fields, models
from odoo.osv import expression
from odoo.tools.translate import _
from odoo.tools.float_utils import float_round
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class InhrtitHolidaysType(models.Model):
    _inherit = "hr.leave.type"


    responsible_id = fields.Many2one(
        'res.users', 'Responsible Leave Officer',
        domain=lambda self: [('groups_id', 'in', self.env.ref('hr_holidays.group_hr_holidays_user').id)],
        help="Choose the Leave Officer who will be notified to approve allocation or Leave request")

    leave_validation_type = fields.Selection([
        ('no_validation', 'No Validation'),
        ('hr', 'By Leave Officer'),
        ('manager', "By Employee's Approver"),
        ('both', "By Employee's Approver and Leave Officer")], default='hr', string='Leave Validation')

    allocation_validation_type = fields.Selection(
        selection_add=[
            ('no', 'No validation needed'),
            ('officer', 'Approved by Leave Officer'),
            ('set', "Set by Leave Officer")
        ],default='officer', string='Approval'
    )


    @api.constrains('name')
    def check_name(self):
        for rec in self:
            name_search = self.search([('name', '=', self.name), ('id', '!=', self.id)])
            if len(name_search) > 0:
                raise ValidationError(_('Leave Type can not be duplicate'))