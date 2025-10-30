from odoo import models, fields, api
from odoo.tools import get_fiscal_year
from datetime import datetime

class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model
    def get_fiscal_year_dates(self):
        company = self.env.user.company_id
        today = datetime.today()
        fiscal_year_start, fiscal_year_end = get_fiscal_year(today, day=company.fiscalyear_last_day, month=int(company.fiscalyear_last_month))
        return {
            'start_date': fiscal_year_start.strftime("%Y-%m-%d"),
            'end_date': fiscal_year_end.strftime("%Y-%m-%d"),
        }