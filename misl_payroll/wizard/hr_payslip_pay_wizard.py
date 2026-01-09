from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class PayslipPay(models.Model):
    _name = 'payslip.pay'

    journal_id = fields.Many2one('account.journal', string='Journal')
    credit_account_id = fields.Many2one('account.account', string='Credit Account')
    debit_account_id = fields.Many2one('account.account', string='Debit Account')
    slip_ids = fields.Many2many('hr.payslip', string='Payslips')
    total_amount = fields.Float(string='Total Payable Amount', compute='compute_total_amount')
    payslip_batch_id = fields.Many2one('hr.payslip.run')

    @api.depends('slip_ids.total_payable')
    def compute_total_amount(self):
        for rec in self:
            rec.total_amount = sum(line.total_payable for line in rec.slip_ids)

    @api.onchange('journal_id')
    def onchange_journal_id(self):
        if self.journal_id:
            self.credit_account_id = self.journal_id.default_account_id

    def action_create_payments(self):
        if any(line.state != 'verify' for line in self.slip_ids):
            raise ValidationError(_('There is a payslip line which is already paid'))
        if len(self.slip_ids.filtered(lambda l: l.state == 'verify')) == 0 or self.total_amount <= 0:
            raise ValidationError(_('Nothing to Pay'))
        if self.total_amount > 0:
            move_lines = []
            move_lines.append((0, 0,
                               {
                                   'account_id': self.debit_account_id.id,
                                   'currency_id': self.payslip_batch_id.company_id.currency_id.id,
                                   'debit': self.total_amount,
                                   'credit': 0.0}))

            move_lines.append((0, 0,
                               {
                                   'account_id': self.credit_account_id.id,
                                   'currency_id': self.payslip_batch_id.company_id.currency_id.id,
                                   'credit': self.total_amount,
                                   'debit': 0.0}))

            move = self.env['account.move'].create(
                {
                    'move_type': 'entry',
                    'date': fields.date.today(),
                    'journal_id': self.journal_id.id,
                    'ref': self.payslip_batch_id.name,
                    'line_ids': move_lines,
                    'payslip_batch_id': self.payslip_batch_id.id
                }
            )

            move.action_post()

        for line in self.slip_ids:
            line.write(
                {
                    'state': 'paid'
                }
            )
        for payslip in self.slip_ids:
            self.env['misl.overtime.summary'].sudo().search([
                ('employee_id', '=', payslip.employee_id.id),
                ('is_used_pay', '=', False),
                ('overtime_id.state', '=', 'approved'),
                ('overtime_id.date_from', '<=', payslip.date_from),
                ('overtime_id.date_to', '>=', payslip.date_to),
            ]).write({
                'is_used_pay': True
            })

        return True