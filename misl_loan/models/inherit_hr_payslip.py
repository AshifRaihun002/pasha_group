import calendar
import logging
from datetime import datetime

from odoo import _, api, fields, models

class HrPayslip(models.Model):
    _inherit = "hr.payslip"

    def compute_sheet(self):
        loan_input_type = self.env.ref('misl_loan.input_loan_pay').id

        for payslip in self:
            month = payslip.month
            year = payslip.year
            employee = payslip.employee_id

            loan_records = self.env["misl.loan.breakdown"].search([
                ("month", "=", month),
                ("year", "=", year),
                ("employee_id", "=", employee.id),
                ("status", "=", "not_deducted"),
            ])
            total_loan = sum(loan_records.mapped('amount'))

            # Remove existing loan input lines first

            if total_loan > 0:
                # Make sure to pass the code='LOAN' parameter
                self._create_input_line(
                    payslip,
                    loan_input_type,
                    'Loan Rule',
                    total_loan,
                  # This is crucial for the salary rule to work
                )
                loan_records.write({'status': 'deducted'})

        return super(HrPayslip, self).compute_sheet()

    def _create_input_line(self, payslip, input_type_id, name, amount, code=False):
        input_line_data = {
            'payslip_id': payslip.id,
            'input_type_id': input_type_id,
            'name': name,
            'amount': amount,
        }
        if code:
            input_line_data['code'] = code
        return self.env['hr.payslip.input'].create(input_line_data)
    

