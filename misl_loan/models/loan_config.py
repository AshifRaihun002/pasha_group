from email.policy import strict
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
import sys

class loanConfig(models.Model):
    _name = "misl.loan.config"
    _description = "Employee Loan Configuration"
    _order = "sequence,id"

    def _get_sequence(self):
        others = self.search(
            [("sequence", "<>", False)], order="sequence desc", limit=1
        )
        if others:
            return (others[0].sequence or 0) + 1
        return 1

    name = fields.Char(string='Name')
    loan_type = fields.Selection([
        ('general', 'General'),
        ('pf', 'PF'),
    ], string='Loan Type')
    percentage = fields.Float(string='Percentage')
    multiplier = fields.Float(string='Multiplier')

    line_ids = fields.One2many('misl.loan.config.line', 'loanConfig_id')
    common = fields.Boolean('Common')
    sequence = fields.Integer('Sequence', default=_get_sequence, copy=False)

    def loan_limit_set(self, salary, pf):
        if self.common == True:
            if self.loan_type == 'general':
                return self.multiplier
            elif self.loan_type == 'pf':
                return self.percentage/100
        else:
            flag = 0
            if self.loan_type == 'general':
                for rec in self.line_ids:
                    if rec.to_amount >= salary >= rec.from_amount:
                        flag = 1
                        return rec.multiplier
                    else:
                        if salary >= rec.from_amount and rec.continue_checkbox:
                            flag = 1
                            return rec.multiplier

            else:
                if self.loan_type == 'pf':
                    for rec in self.line_ids:
                        if rec.to_amount >= pf >= rec.from_amount:
                            flag = 1
                            return rec.percentage/100
                        else:
                            if pf >= rec.from_amount and rec.continue_checkbox:
                                flag = 1
                                return rec.percentage/100
                                          
                
            if flag != 1:
                raise ValidationError(_('You are not eligible for loan.'))

    @api.onchange('line_ids')
    def onchange_lines(self):
        for i in range(len(self.line_ids)):
            latest_index = len(self.line_ids)-1
            if i != 0:
                if (self.line_ids[latest_index].from_amount >= self.line_ids[i-1].from_amount and self.line_ids[latest_index].from_amount <= self.line_ids[i-1].to_amount) or (self.line_ids[latest_index].to_amount >= self.line_ids[i-1].from_amount and self.line_ids[latest_index].to_amount <= self.line_ids[i-1].to_amount):
                    raise ValidationError(_('Slab overlaps.'))


class loanConfigLine(models.Model):
    _name = "misl.loan.config.line"
    _description = "Employee Loan Configuration Lines"

    loanConfig_id = fields.Many2one(
        'misl.loan.config', string='Loan Configuration Line')
    from_amount = fields.Float(string='From Amount')
    to_amount = fields.Float(string='To Amount')
    percentage = fields.Float(string='Percentage')
    multiplier = fields.Float(string='Multiplier')
    continue_checkbox = fields.Boolean(string='Continue', default=False)

    @api.onchange('continue_checkbox')
    def onchange_continue_checkbox(self):
        for rec in self:
            if rec.continue_checkbox == True:
                rec.to_amount = 0.0