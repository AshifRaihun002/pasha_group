from odoo import _, api, fields, models
import calendar
import datetime


class PayslipRunInherit(models.Model):
    _inherit = "hr.payslip.run"


    def done_payslip_run(self):
        res = super(PayslipRunInherit, self).done_payslip_run()

        payslip_list = self.env["hr.payslip"].search([("payslip_run_id", "=", self.id)])

        for payslip in payslip_list:
            loan_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "LOAN")]
            )

            if loan_input_line:
                for loan in loan_input_line.loan_breakdown_id:
                    loan_record = self.env["misl.loan.breakdown"].search(
                        [("id", "=", loan.id), ("status", "=", "not_deducted")]
                    )
                    loan_record.sudo().write({"status": "deducted"})

        return res




class InheritHrPayslipInput(models.Model):
    _inherit = "hr.payslip.input"

    loan_breakdown_id = fields.Many2many("misl.loan.breakdown", string="Loan")