from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import datetime,calendar


class InheritResConfig(models.TransientModel):
    _inherit = 'res.config.settings'

    leave_fiscal_start_date = fields.Integer(String='Fiscal month starts at', config_parameter='misl_leave.start_date', default="1")
    leave_fiscal_start_month =  fields.Selection(
        [('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
         ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
         ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December'), ],
        string='Month', config_parameter='misl_leave.start_month', default="1")
    
    
    @api.constrains('leave_fiscal_start_date', 'leave_fiscal_start_month')
    def _check_date_validation(self):
        current_year = fields.datetime.now().year
        if int(self.leave_fiscal_start_date) < 1:
            raise ValidationError(_('Invalid Date Selected!'))
        days_in_month = calendar.monthrange(current_year, int(self.leave_fiscal_start_month))[1]
        if int(self.leave_fiscal_start_date) > days_in_month:
            self.leave_fiscal_start_date = str(days_in_month)


