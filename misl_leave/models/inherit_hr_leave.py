import logging

from odoo import SUPERUSER_ID, api, fields, models, tools, _
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools.translate import _
from datetime import datetime, date, timedelta

_logger = logging.getLogger(__name__)


class InheritLeaveAllocation(models.Model):
    _inherit = "hr.leave.allocation"

    emp_id = fields.Char(related="employee_id.emp_id")


class HrLeaveType(models.Model):
    _inherit = "hr.leave.type"

    is_unpaid_leave = fields.Boolean(default=False)


class InheritHolidaysRequest(models.Model):
    _inherit = ["hr.leave"]

    holiday_status_id = fields.Many2one(
        "hr.leave.type",
        compute="_compute_from_employee_id",
        store=True,
        string="Leave Type",
        required=True,
        readonly=False,
        states={
            "cancel": [("readonly", True)],
            "refuse": [("readonly", True)],
            "validate1": [("readonly", True)],
            "validate": [("readonly", True)],
        },
        domain=[
            "|",
            ("requires_allocation", "=", "no"),
            ("has_valid_allocation", "=", True),
        ],
    )

    is_unpaid_leave = fields.Boolean(related="holiday_status_id.is_unpaid_leave", store=True)
    emp_id = fields.Char(related="employee_id.emp_id")
    designation = fields.Char(related="employee_id.job_title", string="Designation")
    leave_request_date = fields.Date(string="Leave Request Date", default=fields.Datetime.now, readonly=True)
    state = fields.Selection(
        selection_add=[
            ('draft', 'Draft'),
            ('validate1', 'Supervisor Approved'),
            ('validate2', 'Head Approved'),
            ("validate", "HR Approved"),
            ("cancel", "Cancel"),
        ],
        default='draft',  # Override default to 'draft'
        tracking=True
    )

    bridge = fields.Boolean(default=False, groups="hr.group_hr_user", string="Bridge Holiday")
    delegate = fields.Many2one('hr.employee', string="Delegate Responsibility to")
    date_from_before_bridge = fields.Datetime(string="Date from before bridge", compute='_compute_number_of_days')
    date_to_before_bridge = fields.Datetime(string="Date to before bridge", compute='_compute_number_of_days')
    updated_date_from = fields.Datetime(string="Updated Date from after bridge")
    updated_date_to = fields.Datetime(string="Updated Date to after bridge")
    bridge_shift_relation = fields.Boolean(default=False)
    warning_on_bridge = fields.Boolean(default=False)
    warning_msg = fields.Char()

    leave_allocated = fields.Integer(string="Allocated Leave")
    leave_taken = fields.Integer(string="Leave Taken")
    leave_remaining = fields.Integer(string="Remaining Leave")
    leave_summary_id = fields.Many2many('employee.leave.summary', 'leave_id', string="Employee Leave Summary",
                                        compute='_compute_leave_summary')
    holiday_type = fields.Selection([
        ('employee', 'By Employee'),
        ('company', 'By Company'),
        ('department', 'By Department'),
        ('category', 'By Employee Tag')],
        string='Allocation Mode', readonly=True, required=True, default='employee',
        states={'draft': [('readonly', False)], 'confirm': [('readonly', False)]},
        help='By Employee: Allocation/Request for individual Employee, By Employee Tag: Allocation/Request for group of employees in category')

    def find_range(self, request_date):
        start_date = int(self.env['ir.config_parameter'].sudo().get_param('misl_leave.start_date')) or 1
        start_month = int(self.env['ir.config_parameter'].sudo().get_param('misl_leave.start_month')) or 1

        start_year = request_date.year

        if request_date.month < start_month or (request_date.month == start_month and request_date.day < start_date):
            start_year -= 1

        start_at = date(start_year, start_month, start_date)
        end_at = start_at.replace(year=start_year + 1) - timedelta(days=1)

        return start_at, end_at

    @api.depends('employee_id', 'state', 'request_date_from', 'request_date_to')
    def _compute_leave_summary(self):
        for rec in self:
            if not rec.employee_id:
                rec.leave_summary_id = False
                continue

            from_date, to_date = self.find_range(rec.request_date_from or fields.Datetime.now().date())
            if rec.request_date_from and rec.request_date_to:
                from_date2, to_date2 = self.find_range(rec.request_date_to)

                if from_date != from_date2:
                    raise ValidationError(_('Your Leave Request conflicts two fiscal year'))

            employee_leave_data = self.env['employee.leave.summary'].get_leave_summary(rec.employee_id, from_date,
                                                                                       to_date)
            for type_id in employee_leave_data['leave'].keys():
                leave_type_id = self.env['hr.leave.type'].browse(type_id).id
                employee_leave_data['leave'][type_id]['holiday_status_id'] = leave_type_id

            rec['leave_summary_id'] = [(0, 0,
                                        {'name': 'Leave Summary',
                                         'holiday_status_id': item['holiday_status_id'],
                                         'leave_id': rec.id,
                                         'allocated': item['allocate'],
                                         'used': item['used'],
                                         'remaining': item['remaining'],
                                         'employee_id': rec.employee_id.id}) for item in
                                       employee_leave_data['leave'].values()]

    @api.onchange('employee_id')
    def delegate_personnel(self):
        self.delegate = self.employee_id

    def action_confirm(self):
        cancelled = self.filtered(lambda l: l.state == "cancel")
        if cancelled:
            raise UserError(_("Cancelled leave requests cannot be confirmed."))

        not_draft = self.filtered(lambda l: l.state != "draft")
        if not_draft:
            raise UserError(_("Only leave requests in *Draft* can be confirmed."))

        # All remaining records are draft ⇒ set to confirm
        self.write({"state": "confirm"})
        return True

    # @api.constrains('date_from', 'date_to', 'employee_id', 'bridge')
    # def _check_non_working_days(self):
    #     """Validate that leave requests don't fall on weekends or public holidays"""
    #     for record in self:
    #         # Skip validation for draft/cancelled/refused leaves
    #         if record.state in ['draft', 'cancel', 'refuse']:
    #             continue
    #
    #         # Skip validation for unpaid leave if needed (optional)
    #         if record.is_unpaid_leave:
    #             continue
    #
    #         # Skip validation for bridge holidays (they handle it differently)
    #         if record.bridge:
    #             continue
    #
    #         if not record.employee_id or not record.date_from or not record.date_to:
    #             continue
    #
    #         # Get the employee's calendar
    #         calendar = record.employee_id.resource_calendar_id
    #         if not calendar:
    #             continue
    #
    #         # Convert dates to date objects
    #         from_date = record.date_from.date()
    #         to_date = record.date_to.date()
    #
    #         invalid_dates = []
    #         current_date = from_date
    #
    #         while current_date <= to_date:
    #             # Check if it's a weekend (standard weekly schedule)
    #             weekday_int = current_date.weekday()  # Monday=0, Sunday=6
    #
    #             # Check if this weekday is configured as a working day
    #             is_standard_workday = any(
    #                 att.dayofweek == str(weekday_int) for att in calendar.attendance_ids
    #             )
    #
    #             # Convert date to datetime for leave comparison
    #             day_start_dt = fields.Datetime.to_datetime(current_date)
    #             day_end_dt = day_start_dt + timedelta(days=1)
    #
    #             # Check for public holidays
    #             is_public_holiday = self.env['resource.calendar.leaves'].sudo().search_count([
    #                 ('calendar_id', '=', calendar.id),
    #                 ('date_from', '<', day_end_dt),
    #                 ('date_to', '>', day_start_dt),
    #                 ('resource_id', '=', False)  # Global leaves
    #             ]) > 0
    #
    #             if not is_standard_workday:
    #                 day_name = current_date.strftime('%A')
    #                 invalid_dates.append(f"{current_date.strftime('%Y-%m-%d')} ({day_name})")
    #             elif is_public_holiday:
    #                 invalid_dates.append(f"{current_date.strftime('%Y-%m-%d')} (Public Holiday)")
    #
    #             current_date = current_date + timedelta(days=1)
    #
    #         # Raise validation error if invalid dates found
    #         if invalid_dates:
    #             error_msg = _("Cannot apply leave on non-working days:\n")
    #             error_msg += "\n".join(invalid_dates[:5])  # Show first 5 dates
    #             if len(invalid_dates) > 5:
    #                 error_msg += f"\n... and {len(invalid_dates) - 5} more day(s)"
    #
    #             raise ValidationError(error_msg)

    def action_cancel(self):
        for rec in self:
            if rec.state in ['cancel', 'validate']:
                raise UserError(_("You cannot cancel a leave that is already in 'Cancel' or 'HR Approved' state."))
            rec.state = 'cancel'

    @api.depends("state", "employee_id", "department_id")
    def _compute_can_approve(self):
        current_employee = self.env.user.employee_id
        for holiday in self:
            try:
                if holiday.state == "validate1":
                    if not (
                            self.env.is_superuser()
                            or self.env.user.has_group(
                        "hr_holidays.group_hr_holidays_manager"
                    )
                            or current_employee
                            in holiday.mapped("employee_id.department_id.manager_id")
                    ):
                        raise UserError(_("You are not allowed to approved it."))
                    else:
                        pass

                elif holiday.state == "confirm" and holiday.validation_type == "both":
                    holiday._check_approval_update("validate1")
                else:
                    holiday._check_approval_update("validate")
            except (AccessError, UserError):
                holiday.can_approve = False
            else:
                holiday.can_approve = True

    def _check_approval_update(self, state):
        """ Check if target state is achievable. """
        if self.env.is_superuser():
            return

        current_employee = self.env.user.employee_id
        is_officer = self.env.user.has_group('hr_holidays.group_hr_holidays_user')
        is_manager = self.env.user.has_group('hr_holidays.group_hr_holidays_manager')

        for holiday in self:
            val_type = holiday.validation_type

            if not is_manager:
                if holiday.state == 'cancel' and state != 'confirm':
                    raise UserError(_('A cancelled leave cannot be modified.'))
                if state == 'confirm':
                    if holiday.state == 'refuse':
                        raise UserError(_('Only a Time Off Manager can reset a refused leave.'))
                    if holiday.date_from and holiday.date_from.date() <= fields.Date.today():
                        if holiday.employee_id != current_employee and holiday.employee_id.parent_id != current_employee:
                            raise UserError(
                                _('Only a Time Off Manager, the employee, or their parent can reset a started leave.'))

                    # 🟢 Modified logic here:
                    if holiday.employee_id != current_employee and holiday.employee_id.parent_id != current_employee:
                        raise UserError(
                            _('Only a Time Off Manager, the employee, or their parent can reset this leave.'))

                else:
                    if val_type == 'no_validation' and current_employee == holiday.employee_id and (
                            is_officer or is_manager):
                        continue
                    holiday.check_access('write')

                    if holiday.employee_id == current_employee \
                            and self.env.user != holiday.employee_id.leave_manager_id \
                            and not is_officer:
                        raise UserError(_('Only a Time Off Officer or Manager can approve/refuse their own requests.'))

                    if (state == 'validate1' and val_type == 'both'):
                        if not is_officer and self.env.user != holiday.employee_id.leave_manager_id:
                            raise UserError(
                                _('You must be either %s\'s manager or Time off Manager to approve this leave') % (
                                    holiday.employee_id.name))

                    if (state == 'validate' and val_type == 'manager') \
                            and self.env.user != holiday.employee_id.leave_manager_id \
                            and not is_officer:
                        raise UserError(_("You must be %s's Manager to approve this leave", holiday.employee_id.name))

                    if not is_officer and (state == 'validate' and val_type == 'hr'):
                        raise UserError(
                            _('You must either be a Time off Officer or Time off Manager to approve this leave'))

    def action_head_approval(self):
        current_employee = self.env.user.employee_id
        leaves = self._get_leaves_on_public_holiday()

        for rec in self:
            if not (
                    self.env.is_superuser()
                    or self.env.user.has_group("hr_holidays.group_hr_holidays_manager")
                    or current_employee
                    in rec.mapped("employee_id.department_id.manager_id")
            ):
                raise UserError(_("You are not allowed to approved it."))

        if any(
                holiday.state not in ["confirm", "validate1"]
                and holiday.validation_type != "no_validation"
                for holiday in self
        ):
            raise UserError(
                _("Time off request must be confirmed in order to approve it.")
            )
        self.write({"state": "validate2"})

    def action_approve(self, check_state=True):
        self.ensure_one()  # ensure only one record is processed

        if check_state and self.state != "confirm":
            raise UserError(_('Time-off request must be confirmed ("To Approve") in order to approve it.'))

        current_employee = self.env.user.employee_id
        self.write({
            "state": "validate1",
            "first_approver_id": current_employee.id,
        })

        if not self.env.context.get("leave_fast_create"):
            self.activity_update()

        allowed_group_ids = [
            "misl_leave.mah_hr_admin",
            "misl_employee.group_hr_employee",
        ]

        hr_admin_logins = {
            u.login
            for u in self.env["res.users"].sudo().search([])
            if u.login and any(u.has_group(group_id) for group_id in allowed_group_ids)
        }

        if self.employee_id and self.employee_id.work_email:
            hr_admin_logins.add(self.employee_id.work_email)

        if hr_admin_logins:
            template = self.env.ref("misl_leave.leave_approval_email_template")
            lang = self.employee_id.sudo().lang or 'en_US'
            # Safety: ensure employee has a language set

            email_values = {
                "email_to": ",".join(hr_admin_logins),
            }
            with self.env.cr.savepoint():
                self.with_context(lang=lang).env.ref("misl_leave.leave_approval_email_template").send_mail(
                    self.id, force_send=True, email_values=email_values
                )
            template.send_mail(self.id, force_send=True, email_values=email_values)

        return True

    def action_validate_leave(self):
        current_employee = self.env.user.employee_id
        leaves = self._get_leaves_on_public_holiday()

        # Validate initial state
        if any(
                holiday.state not in ["confirm", "validate1", "validate2"]
                and holiday.validation_type != "no_validation"
                for holiday in self
        ):
            raise UserError(
                _("Time off request must be confirmed in order to approve it.")
            )

        # First write to set initial state
        self.write({"state": "validate1"})

        # Handle bridge holidays with proper date validation
        if self.bridge:
            # Ensure we have valid dates before proceeding
            if not self.updated_date_from or not self.updated_date_to:
                raise UserError(_("Bridge holidays require both start and end dates"))

            try:
                # Force conversion to proper datetime objects
                date_from = fields.Datetime.to_datetime(self.updated_date_from)
                date_to = fields.Datetime.to_datetime(self.updated_date_to)
            except (ValueError, TypeError):
                raise UserError(_("Invalid date format for bridge holiday"))

            # Write with context that will prevent the problematic validation
            self = self.with_context(
                leave_skip_state_check=True,
                no_update_days=True,
                bypass_date_validation=True,
                skip_date_checks=True  # Additional custom flag
            )

            # First ensure the dates are properly set as datetime objects
            self.write({
                'request_date_from': date_from.date(),
                'request_date_to': date_to.date(),
                'date_from': date_from,
                'date_to': date_to
            })

            # Manually trigger the onchange
            self._onchange_request_parameters()

        # Send delegation email
        delegation_template = self.env.ref("misl_leave.leave_delegation_email_template")
        delegation_template.send_mail(self.id, force_send=True)

        # Prepare for validation
        leaves_second_approver = self.env['hr.leave']
        leaves_first_approver = self.env['hr.leave']

        for leave in self:
            # Skip validation if we're in bridge mode and dates are being handled specially
            if self.bridge and self.env.context.get('skip_date_checks'):
                continue

            if leave.validation_type == 'both':
                leaves_second_approver += leave
            else:
                leaves_first_approver += leave

            if leave.holiday_type != 'employee' or \
                    (leave.holiday_type == 'employee' and len(leave.employee_id) > 1):
                if leave.holiday_type == 'employee':
                    employees = leave.employee_ids
                elif leave.holiday_type == 'category':
                    employees = leave.category_id.employee_ids
                elif leave.holiday_type == 'company':
                    employees = self.env['hr.employee'].search([('company_id', '=', leave.mode_company_id.id)])
                else:
                    employees = leave.department_id.member_ids

                conflicting_leaves = self.env['hr.leave'].with_context(
                    tracking_disable=True,
                    mail_activity_automation_skip=True,
                    leave_fast_create=True
                ).search([
                    ('date_from', '<=', leave.date_to),
                    ('date_to', '>', leave.date_from),
                    ('state', 'not in', ['cancel', 'refuse']),
                    ('holiday_type', '=', 'employee'),
                    ('employee_id', 'in', employees.ids)])

                if conflicting_leaves:
                    if leave.leave_type_request_unit != 'day' or any(
                            l.leave_type_request_unit == 'hour' for l in conflicting_leaves):
                        raise ValidationError(_('You can not have 2 time off that overlaps on the same day.'))

                    # keep track of conflicting leaves states before refusal
                    target_states = {l.id: l.state for l in conflicting_leaves}
                    conflicting_leaves.action_refuse()
                    split_leaves_vals = []
                    for conflicting_leave in conflicting_leaves:
                        if conflicting_leave.leave_type_request_unit == 'half_day' and conflicting_leave.request_unit_half:
                            continue

                        # Leaves in days
                        if conflicting_leave.date_from < leave.date_from:
                            before_leave_vals = conflicting_leave.copy_data({
                                'date_from': conflicting_leave.date_from,
                                'date_to': leave.date_from + timedelta(days=-1),
                                'state': target_states[conflicting_leave.id],
                            })[0]
                            before_leave = self.env['hr.leave'].new(before_leave_vals)
                            before_leave._compute_date_from_to()
                            if before_leave.date_from < before_leave.date_to:
                                split_leaves_vals.append(before_leave._convert_to_write(before_leave._cache))
                        if conflicting_leave.date_to > leave.date_to:
                            after_leave_vals = conflicting_leave.copy_data({
                                'date_from': leave.date_to + timedelta(days=1),
                                'date_to': conflicting_leave.date_to,
                                'state': target_states[conflicting_leave.id],
                            })[0]
                            after_leave = self.env['hr.leave'].new(after_leave_vals)
                            after_leave._compute_date_from_to()
                            if after_leave.date_from < after_leave.date_to:
                                split_leaves_vals.append(after_leave._convert_to_write(after_leave._cache))

                    split_leaves = self.env['hr.leave'].with_context(
                        tracking_disable=True,
                        mail_activity_automation_skip=True,
                        leave_fast_create=True,
                        leave_skip_state_check=True
                    ).create(split_leaves_vals)

                    split_leaves.filtered(lambda l: l.state in 'validate')._validate_leave_request()

                values = leave._prepare_employees_holiday_values(employees)
                leaves = self.env['hr.leave'].with_context(
                    tracking_disable=True,
                    mail_activity_automation_skip=True,
                    leave_fast_create=True,
                    no_calendar_sync=True,
                    leave_skip_state_check=True,
                ).create(values)

                leaves._validate_leave_request()

        # Final state update with additional context to prevent validation errors
        self.with_context(skip_date_checks=True).write({'state': 'validate'})

        leaves_second_approver.write({'second_approver_id': current_employee.id})
        leaves_first_approver.write({'first_approver_id': current_employee.id})

        employee_requests = self.filtered(lambda hol: hol.holiday_type == 'employee')
        employee_requests._validate_leave_request()
        if not self.env.context.get('leave_fast_create'):
            employee_requests.filtered(lambda holiday: holiday.validation_type != 'no_validation').activity_update()
        return True

    @api.depends_context("uid")
    def _compute_description(self):
        self.check_access_rights("read")
        self.check_access_rule("read")

        is_officer = self.env.user.has_group("base.group_user")

        for leave in self:
            if (
                    is_officer
                    or leave.user_id == self.env.user
                    or leave.employee_id.leave_manager_id == self.env.user
            ):
                leave.name = leave.sudo().private_name
            else:
                leave.name = "*****"

    @api.onchange('warning_on_bridge', 'bridge')
    def compute_bridge_warning(self):
        if self.warning_on_bridge and self.bridge:
            self.warning_msg = "WARNING! Your requested dates will create a bridge with other holidays!"
        else:
            self.warning_msg = False

    def get_bridge_days(self, date_from, date_to, employee_id):
        """ Returns a float equals to the timedelta between two dates given as string."""
        if employee_id and date_from and date_to:
            total_days = 0
            emp_holiday_data = []
            warn = False
            return_dict = {}
            updated_date_from = date_from
            updated_date_to = date_to
            bridge_shift_relation = False

            ################################ Create Shift History for Date Range #################################

            from_date_with_time = date_from
            to_date_with_time = date_to
            date_from = date_from.date()
            date_to = date_to.date()

            create_history = self.env["misl.attendance"].sudo().update_or_create_attendance(
                from_date=(date_from - timedelta(30)), to_date=(date_to + timedelta(30)), employee_id=employee_id.id)
            day_count = (date_to - date_from).days + 1

            #################### Fetch holiday data from 30 days before leave start date ######################
            for single_date in ((date_from - timedelta(1)) - timedelta(n) for n in range(30)):
                holiday_data = self.env['misl.attendance'].search([('day_type', 'in', ('weekend', 'holiday')),
                                                                   ('date', '=', single_date),
                                                                   ('employee_id', '=', employee_id.id)])
                if holiday_data:
                    emp_holiday_data.append(holiday_data)
                else:
                    break

            #################### Fetch holiday data till 30 days after leave end date ######################
            for single_date in ((date_to + timedelta(1)) + timedelta(n) for n in range(30)):
                holiday_data = self.env['misl.attendance'].search([('day_type', 'in', ('weekend', 'holiday')),
                                                                   ('date', '=', single_date),
                                                                   ('employee_id', '=', employee_id.id)])
                if holiday_data:
                    emp_holiday_data.append(holiday_data)
                else:
                    break

            day_count_before_after = len(emp_holiday_data) + day_count

            #################### Fetch holiday data between leave dates ######################
            for single_date in ((date_from - timedelta(1)) + timedelta(n) for n in range(day_count)):
                holiday_data = self.env['misl.attendance'].search([('day_type', 'in', ('weekend', 'holiday')),
                                                                   ('date', '=', single_date),
                                                                   ('employee_id', '=', employee_id.id)])
                if holiday_data:
                    emp_holiday_data.append(holiday_data)

            if len(emp_holiday_data) > 0:
                case_in_between = (any(date_from < hol.date < date_to for hol in emp_holiday_data))
                case_before_after = any(hol.date == (date_from - timedelta(1)) for hol in emp_holiday_data) and any(
                    hol.date == (date_to + timedelta(1)) for hol in emp_holiday_data)
                case_before = any(hol.date == (date_from - timedelta(1)) for hol in emp_holiday_data)
                case_after = any(hol.date == (date_to + timedelta(1)) for hol in emp_holiday_data)
                case_first_last = any(hol.date == date_from for hol in emp_holiday_data) and any(
                    hol.date == date_to for hol in emp_holiday_data)
                case_first_after = any(hol.date == date_from for hol in emp_holiday_data) and any(
                    hol.date == (date_to + timedelta(1)) for hol in emp_holiday_data)
                case_last_before = any(hol.date == date_to for hol in emp_holiday_data) and any(
                    hol.date == (date_from - timedelta(1)) for hol in emp_holiday_data)

                if (case_before_after):
                    updated_date_from = sorted(data.date for data in emp_holiday_data)[0]
                    updated_date_to = sorted(data.date for data in emp_holiday_data)[len(emp_holiday_data) - 1]
                    total_days = (updated_date_to - updated_date_from).days + 1
                    bridge_shift_relation = True
                    warn = True

                elif (case_before and case_in_between) or (case_after and case_in_between):
                    updated_date_from = min(sorted(data.date for data in emp_holiday_data)[0], date_from)
                    updated_date_to = max(sorted(data.date for data in emp_holiday_data)[len(emp_holiday_data) - 1],
                                          date_to)
                    total_days = (updated_date_to - updated_date_from).days + 1
                    bridge_shift_relation = True
                    warn = True

                elif (case_in_between) or (case_first_last):
                    total_days = day_count
                    updated_date_from = min(sorted(data.date for data in emp_holiday_data)[0], date_from)
                    updated_date_to = max(sorted(data.date for data in emp_holiday_data)[len(emp_holiday_data) - 1],
                                          date_to)
                    bridge_shift_relation = True
                    warn = True


                elif case_first_after or case_last_before:
                    updated_date_from = sorted(data.date for data in emp_holiday_data)[0]
                    updated_date_to = sorted(data.date for data in emp_holiday_data)[len(emp_holiday_data) - 1]
                    total_days = (updated_date_to - updated_date_from).days + 1
                    bridge_shift_relation = True
                    warn = True

                else:
                    bridge_shift_relation = False
                    total_days = self._get_number_of_days(from_date_with_time, to_date_with_time, employee_id.id)[
                        'days']

            else:
                bridge_shift_relation = False
                total_days = self._get_number_of_days(from_date_with_time, to_date_with_time, employee_id.id)['days']

            return_dict = {'total_days': total_days,
                           'warning': warn,
                           'date_from_before_bridge': from_date_with_time,
                           'date_to_before_bridge': to_date_with_time,
                           'updated_date_from': updated_date_from,
                           'updated_date_to': updated_date_to,
                           'bridge_shift_relation': bridge_shift_relation}

            return return_dict

        return 0

    def compute_number_of_days(self):
        self._compute_number_of_days()

    @api.depends('date_from', 'date_to', 'employee_id', 'bridge')
    def _compute_number_of_days(self):
        for holiday in self:
            days = holiday.number_of_days or 0
            if not self.env.context.get('no_update_days'):
                if not holiday.bridge or (holiday.employee_ids and not holiday.employee_id):
                    self.bridge_shift_relation = False
                    self.updated_date_from = self.date_from
                    self.updated_date_to = self.date_to
                    return super(InheritHolidaysRequest, self)._compute_number_of_days()
                else:
                    if holiday.date_from and holiday.date_to and holiday.employee_id:
                        bridge_data = holiday.get_bridge_days(holiday.date_from, holiday.date_to, holiday.employee_id)
                        bridge_days = bridge_data['total_days']
                        holiday.number_of_days = bridge_days
                        holiday.warning_on_bridge = bridge_data['warning']
                        holiday.updated_date_from = bridge_data['updated_date_from']
                        holiday.updated_date_to = bridge_data['updated_date_to']
                        holiday.date_from_before_bridge = bridge_data['date_from_before_bridge']
                        holiday.date_from_before_bridge = bridge_data['date_to_before_bridge']
                        holiday.bridge_shift_relation = bridge_data['bridge_shift_relation']

                        avg_hours = holiday.employee_id.resource_calendar_id.hours_per_day
                        res = {'days': bridge_days,
                               'hours': bridge_days * avg_hours}

                        if holiday.request_unit_half and res['hours'] > 0:
                            holiday.number_of_days = 0.5

                    else:
                        holiday.number_of_days = 0

            else:
                holiday.number_of_days = days

