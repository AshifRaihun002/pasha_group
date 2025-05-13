import calendar
import logging
from datetime import datetime

from odoo import _, api, fields, models

class HrPayslip(models.Model):
    _inherit = "hr.payslip"


    @api.onchange("employee_id", "date_from", "date_to")
    def onchange_employee(self):
        res = super(HrPayslip, self).onchange_employee()
        
        if self.month and self.year:
            loan_record = self.env["misl.loan.breakdown"].search(
                [("month", "=", self.month), ("year", "=", self.year)]
            )

            if loan_record:
                for rec in loan_record:
                    loan_state = self.env["misl.loan"].search(
                        [
                            ("employee_id", "=", self.employee_id.id),
                            ("id", "=", rec.line_id.id),
                            ("state", "=", "disbursed"),
                            ("status", "=", "not_deducted"),
                        ]
                    )
                if loan_state:
                    loan_inputs = {
                        "amount": loan_record.amount,
                        "loan_breakdown_id": loan_record.id,
                    }

                    for item in self.input_line_ids:
                        if item.code == "LOAN":
                            item.amount = loan_inputs["amount"]
                            item.loan_breakdown_id = loan_inputs["loan_breakdown_id"]
        return res
    

    def onchange_employee_id(self, date_from, date_to, employee_id, contract_id):
        res_id = super(HrPayslip, self).onchange_employee_id(date_from, date_to, employee_id, contract_id=False)

        month = self.env.context.get("month")
        year = self.env.context.get("year")
        employee = self.env["hr.employee"].search([("id", "=", employee_id)])
        loan_inputs = {}
        if month and year:
            month_name = calendar.month_name[int(month)]

            loan_record = self.env["misl.loan.breakdown"].search(
                [
                    ("month", "=", month),
                    ("year", "=", year),
                    ("employee_id", "=", employee_id),
                    ("state", "=", "disbursed"),
                    ("status", "=", "not_deducted"),
                ]
            )

            if loan_record:
                total_loan = 0
                loan_breakdown_id = []
                for rec in loan_record:
                    total_loan = total_loan + rec.amount
                    loan_breakdown_id.append(rec.id)

                loan_inputs = {
                    "amount": total_loan,
                    "loan_breakdown_id": loan_breakdown_id,
                }

            input_data = {
                "LOAN": loan_inputs,
            }

            for dict_item in res_id["value"]["input_line_ids"]:
                input_code = dict_item.get("code", " ")
                dict_item.update(input_data.get(input_code, {}))

        return res_id

