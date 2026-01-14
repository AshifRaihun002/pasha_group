import calendar
import logging
from datetime import datetime
from dateutil.relativedelta import relativedelta


from odoo import _, api, fields, models

_logger = logging.getLogger(__name__)


def get_years():
    year_list = []
    for i in range(2015, 2099):
        year_list.append((str(i), str(i)))
    return year_list


class HrPayslip(models.Model):
    _inherit = "hr.payslip"

    bool_select = fields.Boolean(string="#", store=True)
    custom_pay = fields.Char(
        string="",
        default=0,
    )
    residual_amount = fields.Char(string="", store=True)

    month = fields.Selection(
        [
            ("1", "January"),
            ("2", "February"),
            ("3", "March"),
            ("4", "April"),
            ("5", "May"),
            ("6", "June"),
            ("7", "July"),
            ("8", "August"),
            ("9", "September"),
            ("10", "October"),
            ("11", "November"),
            ("12", "December"),
        ],
        string="Month",
    )

    year = fields.Selection(get_years(), string="Year")

    date_from = fields.Date(string="Date From", readonly=False, required=False)
    date_to = fields.Date(string="Date To", readonly=False, required=False)

    total_payable = fields.Float(string='Total Payable', compute='compute_amount', store=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('verify', 'Waiting For Payment'),
        ('done', 'Approved'),
        ('paid', 'Paid'),
        ('cancel', 'Rejected'),
    ])

    is_settled = fields.Boolean(default=False)

    @api.depends('contract_id', 'struct_id')
    def _compute_date_from(self):
        for payslip in self:
            force_date_from = self.env.context.get('force_date_from')
            if force_date_from:
                payslip.date_from = force_date_from
            else:
                # Call super correctly with the current record
                super(HrPayslip, payslip)._compute_date_from()

    @api.depends('date_from', 'contract_id', 'struct_id')
    def _compute_date_to(self):
        for payslip in self:
            force_date_to = self.env.context.get('force_date_to')
            if force_date_to:
                payslip.date_to = force_date_to
            else:
                # Call super correctly with the current record
                super(HrPayslip, payslip)._compute_date_to()

    def open_selected_payslip(self):
        """
        Open the payslip form view for the selected employee's payslip.
        """
        if not self.bool_select:
            return {'type': 'ir.actions.act_window_close'}

        return {
            'name': 'Payslip',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip',
            'view_mode': 'form',
            'view_id': self.env.ref('hr_payroll.view_hr_payslip_form').id,
            'res_id': self.id,
            'target': 'current',
        }

    @api.depends('line_ids.code', 'line_ids.amount')
    def compute_amount(self):
        for rec in self:
            rec.total_payable = sum(line.amount for line in rec.line_ids.filtered(lambda l: l.code == 'NET'))

    @api.onchange("month", "year")
    def compute_period(self):
        for rec in self:
            conf_start_date = (
                self.env["ir.config_parameter"]
                .sudo()
                .get_param("salary.advance.start_date")
            )
            conf_start_month = (
                self.env["ir.config_parameter"]
                .sudo()
                .get_param("salary.advance.start_month")
            )

            conf_end_date = (
                self.env["ir.config_parameter"]
                .sudo()
                .get_param("salary.advance.end_date")
            )
            conf_end_month = (
                self.env["ir.config_parameter"]
                .sudo()
                .get_param("salary.advance.end_month")
            )

            if rec.year and rec.month and conf_start_date and conf_start_month:

                if conf_start_month == "previous":
                    if rec.month == "1":
                        start_month = 12
                        start_year = int(rec.year) - 1
                    else:
                        start_month = int(rec.month) - 1
                        start_year = int(rec.year)

                elif conf_start_month == "current":
                    start_month = int(rec.month)
                    start_year = int(rec.year)

                days_in_start_month = calendar.monthrange(start_month, start_month)[1]
                if int(conf_start_date) > days_in_start_month:
                    conf_start_date = str(days_in_start_month)

                period_start_str = (
                        conf_start_date + "-" + str(start_month) + "-" + str(start_year)
                )
                period_start_date = datetime.strptime(
                    period_start_str, "%d-%m-%Y"
                ).date()

                rec.date_from = period_start_date.replace(day=int(conf_start_date))

            if rec.year and rec.month and conf_end_date and conf_end_month:

                if conf_end_month == "next":
                    if rec.month == "12":
                        end_month = 1
                        end_year = int(rec.year) + 1
                    else:
                        end_month = int(rec.month) + 1
                        end_year = int(rec.year)

                elif conf_end_month == "current":
                    end_month = int(rec.month)
                    end_year = int(rec.year)

                days_in_end_month = calendar.monthrange(end_year, end_month)[1]
                if int(conf_end_date) > days_in_end_month:
                    conf_end_date = str(days_in_end_month)

                period_end_str = (
                        conf_end_date + "-" + str(end_month) + "-" + str(end_year)
                )
                period_end_date = datetime.strptime(period_end_str, "%d-%m-%Y")

                rec.date_to = period_end_date.replace(day=int(conf_end_date))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            _logger.info(f"Creating Payslip for employee_id: {vals.get('employee_id')}")
            payslip_run_id = vals.get("payslip_run_id")
            if payslip_run_id:
                payslip_run = self.env["hr.payslip.run"].browse(payslip_run_id)
                if payslip_run.exists():
                    vals["month"] = payslip_run.month
                    vals["year"] = payslip_run.year

        return super().create(vals_list)


    def get_custom_attendance_worked_days(self, contract, date_from, date_to):
        _logger.info(f"Getting worked day lines for {contract.employee_id.name}")
        company_id = contract.company_id.id
        domain = [
            ("employee_id", "=", contract.employee_id.id),
            ("company_id", "=", company_id),
            ("date", ">=", date_from),
            ("date", "<=", date_to),
        ]
        late_early_conf = self.env["late.early.deduction.config"].search(
            [("company_id", "=", company_id), ("active", "=", True)], limit=1
        )
        att_data = self.env["misl.attendance"].search(domain)

        # Initialize counters
        p_days = a_days = l_days = e_days = leave_days = holidays = 0
        p_hours = a_hours = leave_hours = l_hours = e_hours = 0
        overtime_hours = overtime_days = total_days = total_hours = 0

        for att in att_data:
            total_days += 1
            total_hours += (att.expected_worked_hours or 0)
            if att.state in ("present", "movement", "wfh"):
                p_hours += att.worked_hours
                p_days += 1
                if att.overtime > 0 and att.overtime_approve:
                    overtime_hours += att.overtime
                    overtime_days += 1
                l_days += bool(att.late_by)
                e_days += bool(att.early_by)
                l_hours += att.late_by
                e_hours += att.early_by
            elif att.state in ("absent", "suspend"):
                a_days += 1
                a_hours += att.expected_worked_hours
            elif att.state == "leave":
                leave_hours += att.expected_worked_hours
                leave_days += 1
            elif att.state == "holiday":
                holidays += 1

        present_type = self.env.ref('misl_payroll.work_entry_type_present')
        absent_type = self.env.ref('misl_payroll.work_entry_type_absent')
        late_type = self.env.ref('misl_payroll.work_entry_type_late')
        early_type = self.env.ref('misl_payroll.work_entry_type_early')
        leave_type = self.env.ref('misl_payroll.work_entry_type_leave')
        holiday_type = self.env.ref('misl_payroll.work_entry_type_holiday')
        overtime_type = self.env.ref('misl_payroll.work_entry_type_overtime')
        total_type = self.env.ref('misl_payroll.work_entry_type_total')

        return [
            {
                "name": _("Present Days"),
                "sequence": 2,
                "code": "PRESENT",
                "number_of_days": p_days,
                "number_of_hours": p_hours,
                "contract_id": contract.id,
                "work_entry_type_id": present_type.id,
            },
            {
                "name": _("Absent Days"),
                "sequence": 3,
                "code": "ABSENT",
                "number_of_days": a_days,
                "number_of_hours": a_hours,
                "contract_id": contract.id,
                "work_entry_type_id": absent_type.id,
            },
            {
                "name": _("Late Check In"),
                "sequence": 4,
                "code": "LATE",
                "number_of_days": (
                            l_days // late_early_conf.late_deduct_days) if late_early_conf.late_deduct_days else 0,
                "number_of_hours": l_hours,
                "contract_id": contract.id,
                "work_entry_type_id": late_type.id,
            },
            {
                "name": _("Early Check Out"),
                "sequence": 5,
                "code": "EARLY",
                "number_of_days": (
                            e_days // late_early_conf.early_deduct_days) if late_early_conf.early_deduct_days else 0,
                "number_of_hours": e_hours,
                "contract_id": contract.id,
                "work_entry_type_id": early_type.id,
            },
            {
                "name": _("Leave Days"),
                "sequence": 6,
                "code": "LEAVE",
                "number_of_days": leave_days,
                "number_of_hours": leave_hours,
                "contract_id": contract.id,
                "work_entry_type_id": leave_type.id,
            },
            {
                "name": _("Holidays"),
                "sequence": 7,
                "code": "HOLIDAY",
                "number_of_days": holidays,
                "contract_id": contract.id,
                "work_entry_type_id": holiday_type.id,
            },
            {
                "name": _("Overtime"),
                "sequence": 8,
                "code": "OVERTIME",
                "number_of_days": overtime_days,
                "number_of_hours": overtime_hours,
                "contract_id": contract.id,
                "work_entry_type_id": overtime_type.id,
            },
            {
                "name": _("Total Days"),
                "sequence": 9,
                "code": "TOTAL",
                "number_of_days": total_days,
                "number_of_hours": total_hours,
                "contract_id": contract.id,
                "work_entry_type_id": total_type.id,
            },
        ]

    def _get_worked_day_lines_values(self, domain=None):
        # Call super first to get base values
        res = super(HrPayslip, self)._get_worked_day_lines_values(domain)

        for payslip in self:
            contract = payslip.contract_id
            if not contract:
                continue

            company_id = contract.company_id.id
            date_from = payslip.date_from
            date_to = payslip.date_to

            if not date_from or not date_to:
                continue

            # Your existing attendance calculation logic here
            att_domain = [
                ("employee_id", "=", contract.employee_id.id),
                ("company_id", "=", company_id),
                ("date", ">=", date_from),
                ("date", "<=", date_to),
            ]

            late_early_conf = self.env["late.early.deduction.config"].search(
                [("company_id", "=", company_id), ("active", "=", True)], limit=1
            )
            att_data = self.env["misl.attendance"].search(att_domain)

            # Initialize counters (your existing logic)
            p_days = a_days = l_days = e_days = leave_days = holidays = 0
            p_hours = a_hours = leave_hours = l_hours = e_hours = 0
            overtime_hours = overtime_days = total_days = total_hours = 0

            for att in att_data:
                total_days += 1
                total_hours += (att.expected_worked_hours or 0)
                if att.state in ("present", "movement", "wfh"):
                    p_hours += att.worked_hours
                    p_days += 1
                    if att.overtime > 0 and att.overtime_approve:
                        overtime_hours += att.overtime
                        overtime_days += 1
                    l_days += bool(att.late_by)
                    e_days += bool(att.early_by)
                    l_hours += att.late_by
                    e_hours += att.early_by
                elif att.state in ("absent", "suspend"):
                    a_days += 1
                    a_hours += att.expected_worked_hours
                elif att.state == "leave":
                    leave_hours += att.expected_worked_hours
                    leave_days += 1
                elif att.state == "holiday":
                    holidays += 1

            # Lookup work_entry_type records with error handling
            try:
                present_type = self.env.ref('misl_payroll.work_entry_type_present')
                absent_type = self.env.ref('misl_payroll.work_entry_type_absent')
                late_type = self.env.ref('misl_payroll.work_entry_type_late')
                early_type = self.env.ref('misl_payroll.work_entry_type_early')
                leave_type = self.env.ref('misl_payroll.work_entry_type_leave')
                holiday_type = self.env.ref('misl_payroll.work_entry_type_holiday')
                overtime_type = self.env.ref('misl_payroll.work_entry_type_overtime')
                total_type = self.env.ref('misl_payroll.work_entry_type_total')
            except ValueError as e:
                _logger.warning(f"Work entry type not found: {e}")
                continue

            # Prepare custom entries
            worked_days = [
                {
                    "name": _("Present Days"),
                    "sequence": 2,
                    "code": "PRESENT",
                    "number_of_days": p_days,
                    "number_of_hours": p_hours,
                    "contract_id": contract.id,
                    "work_entry_type_id": present_type.id,
                },
                {
                    "name": _("Absent Days"),
                    "sequence": 3,
                    "code": "ABSENT",
                    "number_of_days": a_days,
                    "number_of_hours": a_hours,
                    "contract_id": contract.id,
                    "work_entry_type_id": absent_type.id,
                },
                {
                    "name": _("Late Check In"),
                    "sequence": 4,
                    "code": "LATE",
                    "number_of_days": (
                                l_days // late_early_conf.late_deduct_days) if late_early_conf and late_early_conf.late_deduct_days else 0,
                    "number_of_hours": l_hours,
                    "contract_id": contract.id,
                    "work_entry_type_id": late_type.id,
                },
                {
                    "name": _("Early Check Out"),
                    "sequence": 5,
                    "code": "EARLY",
                    "number_of_days": (
                                e_days // late_early_conf.early_deduct_days) if late_early_conf and late_early_conf.early_deduct_days else 0,
                    "number_of_hours": e_hours,
                    "contract_id": contract.id,
                    "work_entry_type_id": early_type.id,
                },
                {
                    "name": _("Leave Days"),
                    "sequence": 6,
                    "code": "LEAVE",
                    "number_of_days": leave_days,
                    "number_of_hours": leave_hours,
                    "contract_id": contract.id,
                    "work_entry_type_id": leave_type.id,
                },
                {
                    "name": _("Holidays"),
                    "sequence": 7,
                    "code": "HOLIDAY",
                    "number_of_days": holidays,
                    "contract_id": contract.id,
                    "work_entry_type_id": holiday_type.id,
                },
                {
                    "name": _("Overtime"),
                    "sequence": 8,
                    "code": "OVERTIME",
                    "number_of_days": overtime_days,
                    "number_of_hours": overtime_hours,
                    "contract_id": contract.id,
                    "work_entry_type_id": overtime_type.id,
                },
                {
                    "name": _("Total Days"),
                    "sequence": 9,
                    "code": "TOTAL",
                    "number_of_days": total_days,
                    "number_of_hours": total_hours,
                    "contract_id": contract.id,
                    "work_entry_type_id": total_type.id,
                },
            ]

            # Extend the result with custom worked days
            res.extend(worked_days)

        return res

    def compute_sheet(self):
        """
        Compute the payslip, create the input lines for additions and deductions.
        """
        addition_input_type = self.env.ref('misl_payroll.input_addition_pay').id
        deduction_input_type = self.env.ref('misl_payroll.input_deduction_pay').id
        mobile_bill_type = self.env.ref('misl_payroll.input_mobile_bill').id
        employee_bonus_type = self.env.ref('misl_payroll.input_bonus_employee').id
        overtime_input_type = self.env.ref('misl_payroll.input_overtime_pay').id

        for payslip in self:

            # Extract relevant data
            month = payslip.month
            year = payslip.year
            employee = payslip.employee_id

            # Search for addition records
            addition_records = self.env['addition.deduction'].search([
                ('month', '=', month),
                ('year', '=', year),
                ('employee_id', '=', employee.id),
                ('type', '=', 'addition'),
                ('state', '=', 'confirm'),
                ('is_used_pay', '!=', True),
   # Modify as needed
            ])
            # addition_records=12

            # Search for deduction records
            deduction_records = self.env['addition.deduction'].search([
                ('month', '=', month),
                ('year', '=', year),
                ('employee_id', '=',employee.id),
                ('type', '=', 'deduction'),
                ('state', '=', 'confirm'),
                ('is_used_pay', '!=', True),
           # Modify as needed
            ])
            mobile_bill_record = self.env["mobile.bill"].search(
                [
                    ("employee_id", "=", employee.id),
                    ("month", "=", month),
                    ("year", "=", year),
                    ("status", "=", "not_counted"),
                ]
            )
            overtime_summary = self.env['misl.overtime.summary'].search([
                ('employee_id', '=', employee.id),
                ('overtime_id.date_from', '<=', payslip.date_to),
                ('overtime_id.date_to', '>=', payslip.date_from),
                ('overtime_id.state', '=', 'approved'),
                ('is_used_pay', '=', False),
            ], limit=1)

            employee_bonus_record = self.env["misl.bonus"].search(
                [
                    ('month', '=', month),
                    ('year', '=', year),
                    ('employee_id', '=', employee.id),
                    ("state", "=", "approved"),
                    # ("status", "=", "not_deducted"),
                    ("transaction_type", "=", "payroll"),
                ]
            )

            # Calculate totals for additions and deductions
            total_addition = sum(addition_records.mapped('amount'))
            total_deduction = sum(deduction_records.mapped('amount'))
            mobile_bill = sum(mobile_bill_record.mapped('amount'))
            bonus_amount = sum(employee_bonus_record.mapped('bonus_amount'))


            # Remove existing lines that are related to addition/deduction types
            payslip.input_line_ids.filtered(
                lambda l: l.input_type_id.id in [addition_input_type, deduction_input_type]
            ).unlink()

            # Create ADDITION line
            if total_addition > 0:
                self._create_input_line(payslip, addition_input_type, 'Addition', total_addition)

            # Create DEDUCTION line
            if total_deduction > 0:
                self._create_input_line(payslip, deduction_input_type, 'Deduction', total_deduction)

            if mobile_bill:
                if mobile_bill_record.amount > employee.mobile_bill:
                    extra_mobile_bill = mobile_bill_record.amount - employee.mobile_bill

                    self._create_input_line(payslip, mobile_bill_type, 'Mobile Bill Rule', extra_mobile_bill)

            if employee_bonus_record:
                self._create_input_line(payslip, employee_bonus_type, 'Employee Bonus', bonus_amount)

            if overtime_summary and overtime_summary.total_overtime_amount > 0:
                self._create_input_line(
                    payslip,
                    overtime_input_type,
                    'Overtime Pay',
                    overtime_summary.total_overtime_amount
                )

            # except Exception as e:
            #     # Handle any error
            #     _logger.error(f"Error in computing payslip for {payslip.employee_id.name}: {e}")
        res = super(HrPayslip, self).compute_sheet()
        return res

    def _create_input_line(self, payslip, input_type_id, name, amount):
        """
        Helper method to create an input line in the payslip.
        """
        payslip.write({
            'input_line_ids': [(0, 0, {
                'input_type_id': input_type_id,
                'name': name,
                'amount': amount,
            })]
        })

    def onchange_employee_id(self, date_from, date_to, employee_id, contract_id):
        res_id = super(HrPayslip, self).onchange_employee_id(
            date_from, date_to, employee_id, contract_id=False
        )
        month = self.env.context.get("month")
        year = self.env.context.get("year")
        employee = self.env["hr.employee"].search([("id", "=", employee_id)])

        (
            disciplinary_inputs,
            mobile_bill_inputs,
            loan_inputs,
            bonus_inputs,
            addition_inputs,
            deduction_inputs,
            tax_inputs,
        ) = (dict(), dict(), dict(), dict(), dict(), dict(), dict())

        if month and year:
            month_name = calendar.month_name[int(month)]
            # name_dict = {
            #     "name": "Salary Slip of "
            #     + employee.name
            #     + " for "
            #     + month_name
            #     + "-"
            #     + year
            # }
            res_id["value"][
                "name"
            ] = f"Salary Slip of {employee.name} for {month_name}-{year}"

            # DISCIPLINARY RECORD ========
            disciplinary_record = self.env["misl.punishments"].search(
                [
                    ("employee_id", "=", employee_id),
                    ("month", "=", month),
                    ("year", "=", year),
                    ("type_of", "=", "financial"),
                    ("state", "=", "confirm"),
                ]
            )

            if disciplinary_record:
                amount = sum(int(d.amount) for d in disciplinary_record)
                disciplinary_inputs = {
                    "amount": amount,
                }

            # MOBILE_BILL_RECORD =====
            mobile_bill_record = self.env["mobile.bill"].search(
                [
                    ("employee_id", "=", employee_id),
                    ("month", "=", month),
                    ("year", "=", year),
                    ("status", "=", "not_counted"),
                ]
            )

            if mobile_bill_record:
                if mobile_bill_record.amount > employee.mobile_bill:
                    extra_mobile_bill = mobile_bill_record.amount - employee.mobile_bill

                    mobile_bill_inputs = {
                        "amount": extra_mobile_bill,
                        "mobile_bill_id": mobile_bill_record.id,
                    }

            # Employee Addition Record ==============
            addition_record = self.env["addition.deduction"].search(
                [("employee_id", "=", employee_id), ("month", "=", month), ("year", "=", year),
                 ("type", '=', 'addition'), ("state", '=', 'confirm'),("is_used_pay", '!=', True),])
            if addition_record:
                amount = sum(int(d.amount) for d in addition_record)
                addition_inputs = {
                    "amount": amount,
                }

            # Employee Deduction Record ==============
            deduction_record = self.env["addition.deduction"].search(
                [
                    ("employee_id", "=", employee_id),
                    ("month", "=", month),
                    ("year", "=", year),
                    ("type", '=', 'deduction'),
                    ("state", '=', 'confirm'),
                    ("is_used_pay", '!=', True),
                ]
            )
            if deduction_record:
                amount = sum(int(d.amount) for d in deduction_record)
                deduction_inputs = {
                    "amount": -amount,
                }
            # LOAN_RECORD =====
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

            # BONUS_RECORD ====
            bonus_record = self.env["misl.bonus"].search(
                [
                    ("month", "=", month),
                    ("year", "=", year),
                    ("employee_id", "=", employee_id),
                    ("state", "=", "approved"),
                    ("status", "=", "not_deducted"),
                    ("transaction_type", "=", "payroll"),
                ]
            )

            if bonus_record:
                bonus_inputs = {
                    "amount": bonus_record.bonus_amount,
                    "bonus_id": bonus_record.id,
                }

            # TAX RECORD =====
            if employee.tds_amount:
                tax_inputs = {
                    "amount": employee.tds_amount,
                }
            elif employee.contract_id.tax_config_id:
                annual_medical = 0
                annual_house_rent = 0
                annual_conveyance = 0
                total_tax_amount = 0
                per_month_tax = 0

                # CALCULATE NON TAXABLE AMOUNT

                annual_house_rent = min((employee.contract_id.wage * 0.5 * 12) * 0.5, 300000)

                annual_medical = min((employee.contract_id.wage * 0.5 * 12) * 0.1, 120000)

                annual_conveyance = min((employee.contract_id.wage * 0.5 * 12) * 0.16, 30000)

                non_taxable_amount = (annual_medical + annual_house_rent + annual_conveyance)

                # TAXABLE AMOUNT
                taxable_amount = (
                                             employee.contract_id.wage * 13) - non_taxable_amount  # taxable=(annual earning + bonus) - non_taxable

                tax_rebate_amount = (taxable_amount * 0.2) * 0.15

                total_tax_amount = 0
                tax_config_id = employee.contract_id.tax_config_id

                if taxable_amount > tax_config_id.limit:
                    taxable_amount = taxable_amount - tax_config_id.limit
                    for slab in tax_config_id.slab_ids:
                        if (not slab.from_amount <= taxable_amount <= slab.to_amount and not slab.continued):
                            total_tax_amount = total_tax_amount + ((slab.to_amount - slab.from_amount) + 1) * (
                                        slab.percentage / 100)

                        if slab.from_amount <= taxable_amount <= slab.to_amount:
                            last_slab_residue = (taxable_amount - slab.from_amount - 1)
                            total_tax_amount = total_tax_amount + (last_slab_residue * (slab.percentage / 100))
                            break

                        else:
                            if slab.from_amount <= taxable_amount and slab.continued:
                                last_slab_residue = (taxable_amount - slab.from_amount - 1)
                                total_tax_amount = total_tax_amount + (last_slab_residue * (slab.percentage / 100))
                                break

                    total_tax_amount = total_tax_amount - tax_rebate_amount  # After Rebate from Govt.

                    if total_tax_amount < 5000:
                        total_tax_amount = 5000  # Minimum tax amount must be 5000

                    per_month_tax = total_tax_amount / 12

                    # INTEGRATE IN PAYSLIP
                    tax_inputs = {
                        "amount": per_month_tax,
                    }

            input_data = {
                "DR": disciplinary_inputs,
                "MB": mobile_bill_inputs,
                "SB": bonus_inputs,
                "TAX": tax_inputs,
                "ADD": addition_inputs,
                "DED": deduction_inputs,
                "LOAN": loan_inputs,
            }

            for dict_item in res_id["value"]["input_line_ids"]:
                input_code = dict_item.get("code", " ")
                dict_item.update(input_data.get(input_code, {}))

        _logger.debug(
            f"END input calculations for {employee.name} [{employee.id}] with data: {input_data}"
        )

        return res_id
