from dateutil.relativedelta import relativedelta
from datetime import date, timedelta, datetime
from odoo import models, fields, api, exceptions, _
from odoo.exceptions import UserError, ValidationError


class EvlOvertime(models.Model):
    _name = "misl.overtime"
    _order = "id desc"
    _inherit = ['mail.thread.main.attachment', 'mail.activity.mixin', 'resource.mixin', 'avatar.mixin']

    name = fields.Char(string=u'Name', copy=False,
                       default=lambda self: self.env['ir.sequence'].next_by_code('misl.overtime'))
    date_requested = fields.Datetime(string='Request Date', default=fields.Datetime.now)
    company_id = fields.Many2one('res.company', string="Company")

    # Employee selection based on type (for filtering)
    employee_type = fields.Selection([
        ('employee', 'Employee'),
        ('worker', 'Worker'),
        ('student', 'Student'),
        ('trainee', 'Trainee'),
        ('contractor', 'Contractor'),
        ('freelance', 'Freelancer'),
        ('all', 'All Types'),
    ], string='Employee Type', required=True, default='employee')

    # CHANGED: Multiple employees selection
    employee_ids = fields.Many2many('hr.employee', string="Employees")


    # Date range for attendance selection
    date_from = fields.Date(string="Date From", required=True)
    date_to = fields.Date(string="Date To", required=True)

    # Overtime lines (now contains data for all selected employees)
    overtime_line_ids = fields.One2many('misl.overtime.line', 'overtime_id', string='Overtime Details')

    from_time = fields.Datetime(string="From Time")
    to_time = fields.Datetime(string="To Time")
    note = fields.Text(string="Remarks")

    # Computed fields
    total_overtime_hours = fields.Float(string="Total Overtime Hours", compute="_compute_total_overtime", store=True)
    total_overtime_amount = fields.Monetary(string="Total Overtime Amount", compute="_compute_total_overtime",
                                            store=True)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    # Additional computed fields for summary
    employee_count = fields.Integer(string="Number of Employees", compute="_compute_employee_summary", store=True)
    department_count = fields.Integer(string="Number of Departments", compute="_compute_employee_summary", store=True)
    summary_ids = fields.One2many(
        'misl.overtime.summary',
        'overtime_id',
        string='Employee Summaries',
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('paid', 'Paid'),
    ], string='Status', default='draft', tracking=True)
    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', domain="[('approval_type', '=', 'overtime')]"
    )

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage", copy=False, tracking=True,
        domain="[('company_id', 'in', [company_id, False])]",
        default=lambda self: self.env["approval.line"].search(
            [('config_id.approval_type', '=', 'overtime')],
            order="sequence asc",
            limit=1,
        ),
    )
    is_user_approver = fields.Boolean(string='Is User Approver', compute='_compute_is_user_approver')
    ot_approval_history_ids = fields.One2many(comodel_name='overtime.approve.history', inverse_name='overtime_id', string="Approval History", copy=False, auto_join=True)

    @api.depends('stage_id.user_ids')
    def _compute_is_user_approver(self):
        for rec in self:
            is_erp_manager = False
            has_approval_access = self.env.user in rec.stage_id.user_ids

            # Check if the current user is in the 'erp_manager' group
            erp_manager_group = self.env.ref('base.group_erp_manager')
            if erp_manager_group and self.env.user in erp_manager_group.users:
                is_erp_manager = True

            rec.is_user_approver = has_approval_access or is_erp_manager

    @api.onchange('approval_config_id')
    def onchange_approval_config_id(self):
        for rec in self:
            if rec.approval_config_id:
                rec.stage_id = self.env["approval.line"].search([
                    ('config_id', '=', rec.approval_config_id.id)
                ], limit=1).id

    @api.depends('employee_ids')
    def _compute_employee_summary(self):
        """Compute summary counts for employees and departments"""
        for record in self:
            departments = record.employee_ids.mapped('department_id')
            record.employee_count = len(record.employee_ids)
            record.department_count = len(departments)

    @api.onchange('company_id')
    def set_employee_domain(self):
        """Set domain for employee selection based on company"""
        domain = []
        if not self.company_id:
            domain = "['|', ('contract_id.state', '=', 'open'), ('company_id', '=', False)]"
        elif self.company_id:
            domain = "[('contract_id.state', '=', 'open'), ('company_id', '=', company_id)]"
        else:
            domain = "[('contract_id.state', '=', 'open')]"
        return {'domain': {'employee_ids': domain}}

    def approve_ot(self):
        for record in self:
            if not record.overtime_line_ids:
                raise ValidationError(_("No OT line found for approve the record need records to approve the OT Sheet"))

            # Check if user is authorized to approve
            # if not record.is_user_approver:
            #     raise ValidationError(_("You are not authorized to approve this request."))

            approval_config = record.approval_config_id
            if not approval_config:
                # Try to find default approval config
                approval_config = self.env["approval.config"].search([
                    ("approval_type", "=", 'overtime'),
                ], limit=1)

            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            if not record.stage_id:
                raise ValidationError(_("No current approval stage found."))

            current_stage_sequence = record.stage_id.sequence

            # Get next stage(s) - there should be only one next stage
            next_stages = self.env['approval.line'].sudo().search([
                ('config_id', '=', approval_config.id),
                ('sequence', '>', current_stage_sequence),
            ], order='sequence asc')

            # Create approval history
            history_data = {
                'action_type': 'authorized',
                'overtime_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
                'note': f"Approved by {self.env.user.name}"
            }

            if next_stages:
                # Get the next immediate stage (first one with higher sequence)
                next_stage = next_stages[0]  # Get first record from recordset

                # Update record with next stage
                record.write({
                    'stage_id': next_stage.id,
                    'state': 'confirmed'  # Note: changed from 'confirm' to 'confirmed' to match your state field
                })

                # Create history record
                self.env['overtime.approve.history'].create(history_data)

                # Send notification to next approvers if they exist
                if next_stage.user_ids:
                    for user in next_stage.user_ids:
                        record.activity_schedule(
                            'mail.mail_activity_data_todo',
                            user_id=user.id,
                            summary=f'Overtime Approval Required - {record.name}',
                            note=f'Overtime request {record.name} requires your approval at stage: {next_stage.name}.',
                        )

                # Show success message
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Approved'),
                        'message': _('Overtime request approved and moved to next stage: %s') % next_stage.name,
                        'type': 'success',
                        'sticky': False,
                    }
                }
            else:
                # This is the final stage
                # Check if current stage is marked as final
                final_stages = approval_config.approval_line_ids.filtered(lambda line: line.is_final)

                if not final_stages:
                    # If no stage is marked as final, use the last stage by sequence
                    all_stages = approval_config.approval_line_ids.sorted('sequence')
                    if all_stages and record.stage_id == all_stages[-1]:
                        # This is the last stage
                        record.write({'state': 'approved'})
                        self.env['overtime.approve.history'].create(history_data)

                        return {
                            'type': 'ir.actions.client',
                            'tag': 'display_notification',
                            'params': {
                                'title': _('Final Approval'),
                                'message': _('Overtime request has been fully approved.'),
                                'type': 'success',
                                'sticky': False,
                            }
                        }
                    else:
                        raise ValidationError(_("No next stage found. Please check the approval configuration."))
                else:
                    # Check if current stage is one of the final stages
                    if record.stage_id in final_stages:
                        record.write({'state': 'approved'})
                        self.env['overtime.approve.history'].create(history_data)

                        return {
                            'type': 'ir.actions.client',
                            'tag': 'display_notification',
                            'params': {
                                'title': _('Final Approval'),
                                'message': _('Overtime request has been fully approved.'),
                                'type': 'success',
                                'sticky': False,
                            }
                        }
                    else:
                        raise ValidationError(
                            _("No next stage found, but this is not marked as the final stage. Please check the approval configuration."))

    @api.onchange('employee_type', 'company_id')
    def _onchange_employee_type(self):
        """Filter employees based on selected type and company"""
        self.employee_ids = False  # Clear selected employees
        domain = []

        if self.employee_type and self.employee_type != 'all':
            domain.append(('employee_type', '=', self.employee_type))

        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))

        domain.append(('contract_id.state', '=', 'open'))

        return {'domain': {'employee_ids': domain}}

    @api.onchange('date_from', 'date_to', 'employee_ids')
    def _onchange_dates_employee(self):
        """Fetch attendance data for selected employees and date range"""
        if self.date_from and self.date_to and self.employee_ids:
            if self.date_from > self.date_to:
                raise UserError(_("Date From cannot be greater than Date To"))

            # Clear existing lines
            self.overtime_line_ids = [(5, 0, 0)]

            # Fetch attendance records for all selected employees
            attendance_records = self.env['misl.attendance'].search([
                ('employee_id', 'in', self.employee_ids.ids),
                ('date', '>=', self.date_from),
                ('date', '<=', self.date_to),
                ('overtime', '>', 0),  # Only fetch records with overtime
            ], order='employee_id, date asc')

            lines = []
            for attendance in attendance_records:
                # Calculate overtime amount based on employee's hourly rate
                hourly_rate = attendance.employee_id.hourly_cost or 0
                # overtime_amount = attendance.overtime * hourly_rate

                lines.append((0, 0, {
                    'attendance_id': attendance.id,
                    'employee_id': attendance.employee_id.id,  # Store employee in line
                    'date': attendance.date,
                    'overtime_hours': attendance.overtime,
                    'hourly_rate': hourly_rate,
                    # 'overtime_amount': overtime_amount,
                    'worked_hours': attendance.worked_hours,
                    'expected_worked_hours': attendance.expected_worked_hours,
                    'day_type': attendance.day_type,
                }))

            self.overtime_line_ids = lines

    @api.depends('overtime_line_ids.overtime_hours', 'overtime_line_ids.overtime_amount')
    def _compute_total_overtime(self):
        """Compute total overtime hours and amount for all employees"""
        for record in self:
            total_hours = sum(line.overtime_hours for line in record.overtime_line_ids)
            total_amount = sum(line.overtime_amount for line in record.overtime_line_ids)
            record.total_overtime_hours = total_hours
            record.total_overtime_amount = total_amount

    def action_fetch_attendance(self):
        """Manual action to fetch attendance data"""
        self._onchange_dates_employee()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Attendance data has been fetched successfully for all selected employees.'),
                'type': 'success',
                'sticky': False,
            }
        }

    def action_confirm(self):
        """Confirm overtime request"""
        for record in self:
            if not record.overtime_line_ids:
                raise UserError(_("Please fetch attendance data before confirming."))
            if not record.employee_ids:
                raise UserError(_("Please select at least one employee."))
            record.state = 'confirmed'

    def action_approve(self):
        """Approve overtime request"""
        for record in self:
            record.state = 'approved'

    def action_reject(self):
        """Reject overtime request"""
        for record in self:
            record.state = 'rejected'

    def action_set_to_draft(self):
        """Set back to draft"""
        for record in self:
            record.state = 'draft'

    def action_generate_summary(self):
        """Generate summary records for all employees"""
        self.ensure_one()

        if not self.overtime_line_ids:
            raise UserError(_("Please fetch attendance data before generating summary."))

        # Get or create summary model
        summary_model = self.env['misl.overtime.summary']

        # Delete existing summaries for this overtime
        existing_summaries = summary_model.search([('overtime_id', '=', self.id)])
        existing_summaries.unlink()

        # Group overtime lines by employee
        employees_summary = {}
        for line in self.overtime_line_ids:
            employee_id = line.employee_id.id

            if employee_id not in employees_summary:
                employees_summary[employee_id] = {
                    'employee': line.employee_id,
                    'days': 0,
                    'total_hours': 0,
                    'total_amount': 0,
                    'hourly_rate': line.hourly_rate or line.employee_id.hourly_cost or 0,
                }

            employees_summary[employee_id]['days'] += 1
            employees_summary[employee_id]['total_hours'] += line.overtime_hours
            employees_summary[employee_id]['total_amount'] += line.overtime_amount

        # Create summary records
        summary_records = []
        for emp_id, data in employees_summary.items():
            summary_vals = {
                'overtime_id': self.id,
                'employee_id': emp_id,
                'total_days': data['days'],
                'total_overtime_hours': data['total_hours'],
                'total_overtime_amount': data['total_amount'],
                'hourly_rate': data['hourly_rate'],
            }
            summary_records.append(summary_vals)

        # Create all summaries at once
        if summary_records:
            summary_model.create(summary_records)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Summary generated for %d employees.') % len(summary_records),
                'type': 'success',
                'sticky': False,
            }
        }

    def action_view_overtime_summary(self):
        """View the generated summary"""
        self.ensure_one()

        if not self.summary_ids:
            # Auto-generate summary if not exists
            self.action_generate_summary()

        return {
            'type': 'ir.actions.act_window',
            'name': _('Overtime Summary - %s') % self.name,
            'res_model': 'misl.overtime.summary',
            'view_mode': 'list,form',
            'domain': [('overtime_id', '=', self.id)],
            'context': {
                'default_overtime_id': self.id,
                'search_default_group_by_department': 1,
            },
            'target': 'current',
        }

        # You can create a wizard or tree view to display this summary
        return {
            'type': 'ir.actions.act_window',
            'name': _('Overtime Summary by Employee'),
            'res_model': 'misl.overtime.summary.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_overtime_id': self.id,
                'summary_data': employees_summary,
            }
        }


class MislOvertimeLine(models.Model):
    _name = "misl.overtime.line"
    _description = "Overtime Line"
    _order = "employee_id, date asc"  # Changed order to group by employee

    overtime_id = fields.Many2one('misl.overtime', string='Overtime', required=True, ondelete='cascade')
    attendance_id = fields.Many2one('misl.attendance', string='Attendance')

    # Employee reference in each line (IMPORTANT: Added this field)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, ondelete='cascade')

    # Basic information
    date = fields.Date(string='Date', required=True)

    # Employee department and details
    department_id = fields.Many2one('hr.department', related='employee_id.department_id', string='Department',
                                    store=True)
    emp_id = fields.Char(related='employee_id.emp_id', string='Employee ID', store=True)
    employee_type = fields.Selection([
        ('employee', 'Employee'),
        ('worker', 'Worker'),
        ('student', 'Student'),
        ('trainee', 'Trainee'),
        ('contractor', 'Contractor'),
        ('freelance', 'Freelancer'),
    ], related='employee_id.employee_type', string='Employee Type', store=True)

    # Overtime details
    overtime_hours = fields.Float(string='Overtime Hours', required=True)
    hourly_rate = fields.Monetary(string='Hourly Rate', currency_field='currency_id')
    overtime_amount = fields.Monetary(string='Overtime Amount', currency_field='currency_id', compute='_compute_overtime_amount')

    # Work hours information
    worked_hours = fields.Float(string='Worked Hours')
    expected_worked_hours = fields.Float(string='Expected Hours')
    day_type = fields.Selection([
        ("work", "Work Day"),
        ("weekend", "Weekend"),
        ("holiday", "Holiday"),
        ("leave", "Leave"),
        ("unpaid_leave", "Unpaid Leave"),
        ("suspend", "Suspend"),
    ], string='Day Type')

    # Company information
    company_id = fields.Many2one('res.company', related='overtime_id.company_id', string='Company', store=True)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')

    state = fields.Selection(related='overtime_id.state', string='Status', store=True)

    @api.depends('overtime_hours', 'hourly_rate')
    def _compute_overtime_amount(self):
        """Compute overtime amount based on hours and hourly rate"""
        for line in self:
            line.overtime_amount = line.overtime_hours * line.hourly_rate


class MislOvertimeSummary(models.Model):
    _name = 'misl.overtime.summary'
    _description = 'Overtime Summary'
    _order = 'overtime_id, department_id, employee_id'
    _rec_name = 'employee_id'

    overtime_id = fields.Many2one('misl.overtime', string='Overtime Request', required=True, ondelete='cascade')
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    department_id = fields.Many2one('hr.department', string='Department', related='employee_id.department_id',
                                    store=True)
    employee_type = fields.Selection([
        ('employee', 'Employee'),
        ('worker', 'Worker'),
        ('student', 'Student'),
        ('trainee', 'Trainee'),
        ('contractor', 'Contractor'),
        ('freelance', 'Freelancer'),
    ], string='Employee Type', related='employee_id.employee_type', store=True)

    # Summary fields
    total_days = fields.Integer(string='Number of Days', readonly=True)
    total_overtime_hours = fields.Float(string='Total Overtime Hours', readonly=True)
    total_overtime_amount = fields.Monetary(string='Total Overtime Amount', currency_field='currency_id', readonly=True)
    hourly_rate = fields.Monetary(string='Hourly Rate', currency_field='currency_id', readonly=True)

    # Computed averages
    average_hours_per_day = fields.Float(
        string='Average Hours/Day',
        compute='_compute_averages',
        store=True
    )

    average_amount_per_hour = fields.Float(
        string='Average Amount/Hour',
        compute='_compute_averages',
        store=True
    )

    # Company and currency
    company_id = fields.Many2one('res.company', string='Company', related='overtime_id.company_id', store=True)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='Currency')

    @api.depends('total_days', 'total_overtime_hours', 'total_overtime_amount')
    def _compute_averages(self):
        for summary in self:
            if summary.total_days > 0:
                summary.average_hours_per_day = summary.total_overtime_hours / summary.total_days
            else:
                summary.average_hours_per_day = 0

            if summary.total_overtime_hours > 0:
                summary.average_amount_per_hour = summary.total_overtime_amount / summary.total_overtime_hours
            else:
                summary.average_amount_per_hour = 0

    def action_view_detailed_lines(self):
        """View detailed overtime lines for this employee"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Detailed Overtime - %s') % self.employee_id.name,
            'res_model': 'misl.overtime.line',
            'view_mode': 'list,form',
            'domain': [
                ('overtime_id', '=', self.overtime_id.id),
                ('employee_id', '=', self.employee_id.id)
            ],
            'context': {
                'search_default_group_by_employee': False,
            },
            'target': 'current',
        }

class OvertimeApproveHistory(models.Model):
    _name = 'overtime.approve.history'
    _rec_name = 'overtime_id'
    _description = 'Approval History'

    date = fields.Datetime('Date', default=fields.Datetime.now)
    stage_id = fields.Many2one('approval.line', string='Approval Stage')
    user_id = fields.Many2one('res.users', 'Action Taken By', default=lambda self: self.env.user)
    action_type = fields.Selection(
        [
            ('authorized', 'Authorized'),
            ('sent_back', 'Sent Back'),
            ('review', 'Review')
        ],
        required=True
    )
    overtime_id = fields.Many2one(
        comodel_name='misl.overtime',
        string="OT ID",
        required=True,
        ondelete='cascade',
        index=True,
        copy=False)
    note = fields.Text('Note', translate=True)