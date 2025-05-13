from odoo import models, fields, api, _

class CSApprovalConfig(models.Model):
    _inherit = 'approval.config'

    company_id = fields.Many2one(
        "res.company", string="Company", default=lambda self: self.env.company
    )

    approval_type = fields.Selection(
        selection_add=[('hr_payslip_batch', 'HR Payslip Batch'),('bonus_batch','Bonus Batch')],
        ondelete={'hr_payslip_batch': 'set default', 'bonus_batch': 'set default'}
    )
    allow_to_pay = fields.Boolean(string="Allow to Pay")