import calendar
import datetime
from calendar import month_name
from typing import ItemsView

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


def get_years():
    year_list = []
    for i in range(2015, 2099):
        year_list.append((str(i), str(i)))
    return year_list


def is_leap_Year(y):
    if y % 400 == 0:
        return True
    if y % 100 == 0:
        return False
    if y % 4 == 0:
        return True
    else:
        return False


class PayslipRunInherit(models.Model):
    _inherit = "hr.payslip.run"

    paid_amount = fields.Char(string="", store=True)

    credit_note = fields.Boolean(
        string='Credit Note',
        help="If its checked, indicates that all payslips generated from here are refund payslips."
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("verify", "Confirmed"),
            ("approve", "Approved"),
            ("done", "Done"),
            ('paid', 'Paid'),
            ("close", "Cancelled"),
        ],
        string="Status",
        index=True,
        readonly=True,
        copy=False,
        default="draft",
    )

    company_id = fields.Many2one("res.company", string="Company", tracking=True)
    department_id = fields.Many2one("hr.department", string="Department", tracking=True)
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

    select_all_bool = fields.Boolean(string='If all can be selected', compute='compute_select_all')
    deselect_all_bool = fields.Boolean(string='If all can be selected', compute='compute_deselect_all')
    slip_ids = fields.One2many(readonly=False)
    move_ids = fields.One2many('account.move', 'payslip_batch_id', string='Journal Entries')
    je_count = fields.Integer(compute='compute_journal_entry_count')
    show_pay = fields.Boolean(compute='compute_show_pay')

    @api.depends('slip_ids.state')
    def _compute_all_paid(self):
        for record in self:
            if not record.slip_ids:
                record.all_slips_paid = False
                continue

            # Filter out cancelled slips
            active_slips = record.slip_ids.filtered(lambda s: s.state != 'close')

            if not active_slips:
                record.all_slips_paid = False
            else:
                # Check if ALL active slips are paid
                all_paid = all(slip.state == 'paid' for slip in active_slips)
                record.all_slips_paid = all_paid

                # Auto-update state to 'paid' if all are paid
                if all_paid and record.state != 'paid':
                    record.state = 'paid'
                # If not all are paid and state is 'paid', revert to 'done'
                elif not all_paid and record.state == 'paid':
                    record.state = 'done'

    all_slips_paid = fields.Boolean(
        string="All Slips Paid",
        compute="_compute_all_paid",
        store=True
    )

    def open_selected_payslip(self):
        """
        Open the payslip form view for the selected employee's payslip.
        """
        selected_payslip = self.slip_ids.filtered(lambda slip: slip.bool_select)

        if not selected_payslip:
            return {'type': 'ir.actions.act_window_close'}

        return {
            'name': 'Payslip',
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip',
            'view_mode': 'form',
            'view_id': self.env.ref('hr_payroll.view_hr_payslip_form').id,
            'res_id': selected_payslip.id,
            'target': 'current',
        }

    def compute_show_pay(self):
        for rec in self:
            if any(line.state == 'verify' for line in rec.slip_ids):
                rec.show_pay = True
            else:
                rec.show_pay = False

    def compute_journal_entry_count(self):
        for rec in self:
            rec.je_count = len(rec.move_ids)

    @api.depends('slip_ids.bool_select')
    def compute_select_all(self):
        for rec in self:
            if any(not line.bool_select for line in rec.slip_ids.filtered(lambda l: l.state == 'verify')):
                rec.select_all_bool = True
            else:
                rec.select_all_bool = False

    @api.depends('slip_ids.bool_select')
    def compute_deselect_all(self):
        for rec in self:
            if any(line.bool_select for line in rec.slip_ids.filtered(lambda l: l.state == 'verify')):
                rec.deselect_all_bool = True
            else:
                rec.deselect_all_bool = False

    @api.onchange("month", "year")
    def onchange_date(self):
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
                dt = conf_start_date
                if conf_start_month == "previous":
                    if rec.month == "1":
                        mon = 12
                        yr = int(rec.year) - 1
                    else:
                        mon = int(rec.month) - 1
                        yr = int(rec.year)
                    if (
                            conf_start_date == "31"
                            or conf_start_date == "30"
                            or conf_start_date == "29"
                    ):
                        if mon == 4 or mon == 6 or mon == 9 or mon == 11:
                            dt = 30
                        elif mon == 2:
                            if is_leap_Year(int(yr)) == True:
                                dt = 29
                            else:
                                dt = 28
                        else:
                            dt = conf_start_date
                    rec.date_start = datetime.date(yr, mon, int(dt))

                elif conf_start_month == "current":
                    if (
                            conf_start_date == "31"
                            or conf_start_date == "30"
                            or conf_end_date == "29"
                    ):
                        if (
                                rec.month == "4"
                                or rec.month == "6"
                                or rec.month == "9"
                                or rec.month == "11"
                        ):
                            dt = 30
                        elif rec.month == "2":
                            if is_leap_Year(int(rec.year)) == True:
                                dt = 29
                            else:
                                dt = 28
                    else:
                        dt = conf_start_date
                    rec.date_start = datetime.date(
                        int(rec.year), int(rec.month), int(dt)
                    )

            if rec.year and rec.month and conf_end_date and conf_end_month:
                dt = conf_end_date
                if conf_end_month == "next":
                    mon = (int(rec.month) + 1) % 12
                    if (
                            conf_end_date == "31"
                            or conf_end_date == "30"
                            or conf_end_date == "29"
                    ):
                        if mon == 4 or mon == 6 or mon == 9 or mon == 11:
                            dt = 30
                        elif mon == 2:
                            if is_leap_Year(int(rec.year)) == True:
                                dt = 29
                            else:
                                dt = 28
                    else:
                        dt = conf_end_date
                    if rec.month == "12":
                        yr = int(rec.year) + 1
                    else:
                        yr = int(rec.year)
                    rec.date_end = datetime.date(yr, mon, int(dt))

                elif conf_end_month == "current":
                    if (
                            conf_end_date == "31"
                            or conf_end_date == "30"
                            or conf_end_date == "29"
                    ):
                        if (
                                rec.month == "4"
                                or rec.month == "6"
                                or rec.month == "9"
                                or rec.month == "11"
                        ):
                            dt = 30
                        elif rec.month == "2":
                            if is_leap_Year(int(rec.year)) == True:
                                dt = 29
                            else:
                                dt = 28
                    else:
                        dt = int(conf_end_date)
                    rec.date_end = datetime.date(int(rec.year), int(rec.month), int(dt))

    @api.onchange("company_id", "department_id", "month", "year")
    def onchange_name(self):

        for rec in self:
            rec.name = ""
            month_name = calendar.month_name[int(rec.month)]
            if month_name and rec.year and rec.company_id:
                if rec.department_id:
                    payslip_name = (
                            "Payroll for "
                            + rec.company_id.name
                            + ", "
                            + str(rec.department_id.name)
                            + " - "
                            + month_name
                            + ", "
                            + str(rec.year)
                    )
                else:
                    payslip_name = (
                            "Payroll for "
                            + rec.company_id.name
                            + " - "
                            + month_name
                            + ", "
                            + str(rec.year)
                    )
                rec.name = payslip_name
    # this function for community version

    # def done_payslip_run(self):
    #     for line in self.slip_ids:
    #         line.action_payslip_done()
    #     return self.write({'state': 'done'})

    def done_payslip_run(self):
        res = super(PayslipRunInherit, self)
        for slip in self.slip_ids:
            slip.action_payslip_done()  # This should mark individual payslip as done

            # Mark the payslip run (batch) as done
        self.write({'state': 'done'})

        # Then execute your custom logic
        payslip_list = self.env["hr.payslip"].search([("payslip_run_id", "=", self.id)])

        payslip_list = self.env["hr.payslip"].search([("payslip_run_id", "=", self.id)])

        for payslip in payslip_list:
            pf_lines = self.env["hr.payslip.line"].search(
                [("slip_id", "=", payslip.id), ("code", "=", "PF")]
            )

            if pf_lines and pf_lines.amount != 0:
                vals = {
                    "employee_id": pf_lines.employee_id.id,
                    "pf_config_id": pf_lines.employee_id.contract_id.pf_config_id.id,
                    "date_start": self.date_start,
                    "date_end": self.date_end,
                    "month": payslip.month,
                    "year": payslip.year,
                    "pf_type": "payroll",
                    "state": "confirm",
                    "payslip_line_id": payslip.id,
                    "monthly_deduction": abs(pf_lines.amount),
                }
                self.env["provident.fund"].create(vals)

            tax_lines = self.env["hr.payslip.line"].search(
                [("slip_id", "=", payslip.id), ("code", "=", "TAX")]
            )

            if tax_lines and tax_lines.amount != 0:
                vals = {
                    "employee_id": tax_lines.employee_id.id,
                    "tax_config_id": tax_lines.employee_id.contract_id.tax_config_id.id,
                    "date_start": self.date_start,
                    "date_end": self.date_end,
                    "month": payslip.month,
                    "year": payslip.year,
                    "amount": tax_lines.amount,
                }
                self.env["misl.tax"].create(vals)

            mobile_bill_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "MB")]
            )

            if mobile_bill_input_line:
                for bill in mobile_bill_input_line:
                    mobile_bill_record = self.env["mobile.bill"].search(
                        [
                            ("id", "=", bill.mobile_bill_id.id),
                            ("status", "=", "not_counted"),
                        ]
                    )
                    mobile_bill_record.sudo().write({"status": "counted"})

            loan_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "LOAN")]
            )

            if loan_input_line:
                for loan in loan_input_line.loan_breakdown_id:
                    loan_record = self.env["misl.loan.breakdown"].search(
                        [("id", "=", loan.id), ("status", "=", "not_deducted")]
                    )
                    loan_record.sudo().write({"status": "deducted"})

            bonus_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "SB")]
            )

            if bonus_input_line:
                for bonus in bonus_input_line.bonus_id:
                    bonus_record = self.env["misl.bonus"].search(
                        [("id", "=", bonus.id), ("status", "=", "not_deducted")]
                    )
                    bonus_record.sudo().write({"status": "deducted"})
                    bonus_record.bonus_batch_id.action_disburse()

            addition_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "ADD")]
            )
            if addition_input_line:
                self.env["addition.deduction"].search([
                    ("employee_id", "=", payslip.employee_id.id),
                    ("month", "=", payslip.month),
                    ("year", "=", payslip.year),
                    ("type", "=", "addition"),
                    ("state", "=", "confirm"),
                    ("is_used_pay", "=", False),
                ]).sudo().write({"is_used_pay": True})

            # ✅ Handle DEDUCTION Records
            deduction_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "DED")]
            )
            if deduction_input_line:
                self.env["addition.deduction"].search([
                    ("employee_id", "=", payslip.employee_id.id),
                    ("month", "=", payslip.month),
                    ("year", "=", payslip.year),
                    ("type", "=", "deduction"),
                    ("state", "=", "confirm"),
                    ("is_used_pay", "=", False),
                ]).sudo().write({"is_used_pay": True,
                                 "state": 'done',})


        return res
    # this is for Enterprise version
    def action_validate(self):
        res = super(PayslipRunInherit, self).action_validate()
        payslip_list = self.env["hr.payslip"].search([("payslip_run_id", "=", self.id)])

        for payslip in payslip_list:

            addition_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "ADD")]
            )
            if addition_input_line:
                self.env["addition.deduction"].search([
                    ("employee_id", "=", payslip.employee_id.id),
                    ("month", "=", payslip.month),
                    ("year", "=", payslip.year),
                    ("type", "=", "addition"),
                    ("state", "=", "confirm"),
                    ("is_used_pay", "=", False),
                ]).sudo().write({"is_used_pay": True})

            # ✅ Handle DEDUCTION Records
            deduction_input_line = self.env["hr.payslip.input"].search(
                [("payslip_id", "=", payslip.id), ("code", "=", "DED")]
            )
            if deduction_input_line:
                self.env["addition.deduction"].search([
                    ("employee_id", "=", payslip.employee_id.id),
                    ("month", "=", payslip.month),
                    ("year", "=", payslip.year),
                    ("type", "=", "deduction"),
                    ("state", "=", "confirm"),
                    ("is_used_pay", "=", False),
                ]).sudo().write({"is_used_pay": True,
                                 "state": 'done', })

        return res



    ########################################### approval module integration ############################################

    payslip_batch_type = fields.Selection(
        [
            ("hr_payslip_batch", "HR Payslip Batch"),
        ],
        default="hr_payslip_batch",
        string="HR Payslip Batch",
        required=True,
    )
    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', domain="[('approval_type', '=', 'hr_payslip_batch')]"
    )

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage", copy=False, tracking=True,
        domain="[('config_id', '=', approval_config_id), ('config_id', '!=', False)]"
    )

    # next_stage_id = fields.Many2one(
    #     related="stage_id.next_stage_id", string="Next Stage"
    # )

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        return self.env["approval.config"].search([], order=order)

    @api.onchange("payslip_batch_type")
    def onchange_type_id(self):
        for rec in self:
            domain_approval_conf = [("approval_type", "=", rec.payslip_batch_type)]
            rec.stage_id = (
                self.env["approval.config"].search(domain_approval_conf, limit=1).id
            )

    is_final = fields.Boolean(
        string="Is Final",
        compute="_compute_is_final",
    )

    def _compute_is_final(self):
        for records in self:
            if records.stage_id.final_stage:
                records.is_final = True
            else:
                records.is_final = False

    user_can_approve = fields.Boolean(string='Can Approve',compute="_compute_user_can_approve", default=False)

    def _compute_user_can_approve(self):
        for rec in self:
            can_approve = (
                    self.env.user
                    in rec.sudo().stage_id.mapped("user_ids")
                    or self.env.user.has_group("base.group_erp_manager")
                    or self.env.user.has_group("base.group_system")
            )
            rec.sudo().user_can_approve = can_approve

    def action_confirm(self):
        for rec in self:
            if len(rec.slip_ids) >= 1:
                rec.state = 'verify'
            else:
                raise UserError(
                    _("Please add employees to generate and confirm payslips!")
                )

    def action_approve(self):
        for records in self:
            for item in records.slip_ids:
                if self.env.user == item.employee_id.user_id:
                    raise UserError(_("You cannot approve your own request."))
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'hr_payslip_batch')], limit=1)
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = records.stage_id.sequence
            # Find the next stage based on the current stage's sequence
            next_stages = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',
            )
            next_stage = next_stages[0] if next_stages else next_stages
            has_next_stage = True if len(next_stages) == 1 else False
            records.sudo().write({
                "state": "approve" if not has_next_stage else "verify",
                "stage_id": next_stage.id,
            })
            if not has_next_stage:
                res = records.write(  # noqa
                    {
                        "state": "verify",
                        "stage_id": next_stage.id,
                    }
                )
            else:
                vals = records.write(  # noqa
                    {"state": "approve", "stage_id": next_stage.id}
                )
                for payslip in records.slip_ids.filtered(lambda l: l.state == 'draft'):
                    payslip.write(
                        {
                            'state': 'done'
                        }
                    )

    def action_pay(self):
        # Check if all payslips are already paid
        all_paid = all(slip.state == 'paid' for slip in self.slip_ids)

        if all_paid and self.state != 'paid':
            # Update the payslip run status to paid
            self.write({'state': 'paid'})
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Already Paid'),
                    'message': _('All payslips are already marked as paid.'),
                    'type': 'info',
                    'sticky': False,
                }
            }

        return {
            'name': _('Salary Payment'),
            'res_model': 'payslip.pay',
            'view_mode': 'form',
            'context': {
                'active_ids': self.ids,
                'default_slip_ids': [
                    (6, 0, self.slip_ids.filtered(lambda l: l.state == 'verify' and l.bool_select).ids)],
                'default_payslip_batch_id': self.id
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def select_all(self):
        for line in self.slip_ids.filtered(lambda l: l.state == 'verify'):
            line.bool_select = True

    def deselect_all(self):
        for line in self.slip_ids.filtered(lambda l: l.state == 'verify'):
            line.bool_select = False

    def action_view_journal_entry(self):
        moves = self.mapped('move_ids')
        action = self.env['ir.actions.actions']._for_xml_id('account.action_move_journal_line')
        if len(moves) > 1:
            action['domain'] = [('id', 'in', moves.ids)]
        elif len(moves) == 1:
            form_view = [(self.env.ref('account.view_move_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form']
            else:
                action['views'] = form_view
            action['res_id'] = moves.id
        else:
            action = {'type': 'ir.actions.act_window_close'}

        return action

    # def action_cancel(self):
    #     for records in self:
    #         if self.env.user == records.employee_ids.user_id:
    #             raise UserError(_('You cannot cancel your own request.'))
    #         for records in self:
    #             records.state = 'cancel'


##################################################################################################################


class InheritHrPayslipInput(models.Model):
    _inherit = "hr.payslip.input"

    loan_breakdown_id = fields.Many2many("misl.loan.breakdown", string="Loan")

    payslip_run_id = fields.Many2one(related="payslip_id.payslip_run_id")

    mobile_bill_id = fields.Many2one("mobile.bill", string="Mobile Bill")

    bonus_id = fields.Many2one("misl.bonus", string="Bonus")

    disciplinary_record_id = fields.Many2one(
        "misl.punishment", string="Disciplinary Action"
    )

    # tax_id = fields.Many2one('misl.tax', string="Tax")
