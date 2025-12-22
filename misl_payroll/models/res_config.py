from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import datetime


class configInherit(models.TransientModel):
    _inherit = 'res.config.settings'

    start_date = fields.Integer(String='Payroll month starts at', config_parameter='salary.advance.start_date')
    end_date = fields.Integer(String='Payroll month ends at', config_parameter='salary.advance.end_date')
    start_month = fields.Selection([('current','Current month'),('previous','Previous month')],String='Current or Previous', 
                config_parameter='salary.advance.start_month')
    end_month = fields.Selection([('current','Current month'),('next','Next month')],String='Current or Previous',
                                    config_parameter='salary.advance.end_month', store=True)

    @api.constrains('start_date','end_date','start_month','end_month')
    def _check_value(self):
        if self.start_date > 31 or self.start_date < 1 or self.end_date > 31 or self.end_date < 1:
            raise ValidationError(_('Enter Value Between 1-31.'))
        if self.start_month==self.end_month and self.end_date<self.start_date:
            raise ValidationError(_('Start date must be before end date.'))