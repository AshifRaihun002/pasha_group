from odoo import models, fields, api, _


class AccountMove(models.Model):
    _inherit = 'account.move'

    payslip_batch_id = fields.Many2one('hr.payslip.run', string='Payslip Batch')

    payslip_id = fields.Many2one('hr.payslip', string='Payslip')