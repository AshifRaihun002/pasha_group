# -*- coding: utf-8 -*-

from datetime import timedelta, datetime

from odoo import models, fields, api, exceptions, _
from odoo.exceptions import UserError, ValidationError
import logging
_logger = logging.getLogger(__name__)


class MovementMain(models.Model):
    _name = 'movement.movement'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Employee Movement"

    _order = "id desc"

    name = fields.Char(string='Movement ID', copy=False, default=False)

    def _default_employee(self):
        return self.env['hr.employee'].search([('user_id', '=', self.env.uid)], limit=1)

    # create_date = fields.Datetime(default=fields.Datetime.now,string="Created on",store= "True")
    employee_id = fields.Many2one('hr.employee', string='Employee', default=_default_employee, store=True)
    company_id = fields.Many2one('res.company', 'Company', related='employee_id.company_id', store=True)
    department_id = fields.Many2one('hr.department', related='employee_id.department_id', store=True)
    job_id = fields.Many2one(related='employee_id.job_id', store=True)
    emp_id = fields.Char(string="Employee Id", related='employee_id.emp_id', store=True)
    parent_id = fields.Many2one(string="Supervisor", related='employee_id.parent_id', store=True)
    old_empid = fields.Char(string="Old Id", store=True)

    counter = fields.Char(string="Counter")
    attendies = fields.Many2many('res.users')

    from_time = fields.Datetime(string='From Time', required=True)
    to_time = fields.Datetime(string='To Time', required=False)
    movement_hours = fields.Char(compute="_compute_movement_hours")
    initiator_id = fields.Many2one("res.users", string="Creator", default=lambda self: self.env.user)
    initial = fields.Boolean(string='Initial Stage', default=True)

    note = fields.Text(string='Reason', required=True)

    movement_type = fields.Selection(
        [
            ("movement", "Movement"),
        ],
        default="movement",
        string="Movement Type",
        required=True,
    )
    type = fields.Selection(
        [
            ("official_movement", "Official Movement"),
            ("personal_movement", "Personal Movement"),
            ("wfh", "Work From Home")
        ],
        default="official_movement",
        string="Type",
        required=True,
    )

    state = fields.Selection(
        [("draft", "Draft"),
         ("confirm", "On-Process"),
         ("approved", "Done"),
         ('cancel', 'Cancel')],
        string="Status",
        copy=False,
        default="draft",
        readonly=True,
        required=True,
    )

    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', domain="[('approval_type', '=', 'move')]",
        compute='_compute_approval_config_id', store=True
    )

    def _get_default_approval_stage(self):
        return self.env['approval.line'].search(
            [('config_id.approval_type', '=', 'move'), ('company_id', '=', self.env.company.id)],
            order="sequence asc", limit=1
        ).id

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage", copy=False, tracking=True, default=_get_default_approval_stage,
        domain="[('config_id', '=', approval_config_id), ('config_id', '!=', False)]"
    )

    # stage_id = fields.Many2one(
    #     "approval.config",
    #     "Approval Stage",
    #     copy=False,
    #     track_visibility="onchange",
    #     group_expand="_read_group_stage_ids",
    #     default=lambda self: self.env["approval.config"].search(
    #         [("approval_type", "=", self.movement_type)],
    #         order="sequence asc", limit=1
    #     ),
    # )
    # next_stage_id = fields.Many2one(
    #     related="stage_id.next_stage_id", string="Next Stage"
    # )


    # is_final = fields.Boolean(related="stage_id.final_stage")
    user_can_approve = fields.Boolean(compute="_compute_user_can_approve")
    admin_check_compute = fields.Boolean(compute='admin_check', default='False')
    to_approve = fields.Boolean(compute="_compute_to_approve", store=True)

    @api.depends("user_can_approve")
    def _compute_to_approve(self):
        for rec in self:
            rec.to_approve = rec._compute_user_can_approve

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        return self.env["approval.config"].search([], order=order)

    @api.depends("from_time", "to_time")
    def _compute_movement_hours(self):
        for rec in self:
            if rec.from_time and rec.to_time:
                time_delta = rec.to_time - rec.from_time
                days = time_delta.days + 1
                total_seconds = days * time_delta.seconds
                total_hours = f"{(total_seconds // 3600):02d}:{((total_seconds % 3600) // 60):02d}"
                total_days = f"({days} Days)"
                rec.movement_hours = f"{total_hours} Hours {total_days if days > 1 else ''}"
            else:
                rec.movement_hours = None


    @api.depends('company_id')
    def _compute_approval_config_id(self):
        for record in self:
            approval = self.env['approval.config'].search(
                [('approval_type', '=', 'move'), ('company_id', '=', record.company_id.id)], limit=1,
            )
            record.approval_config_id = approval.id if approval else False

    def mail_sender(self, message, receipant_ids):
        self.message_post(body=(str(message)), partner_ids=receipant_ids)

    def unlink(self):
        state_description_values = {elem[0]: elem[1] for elem in self._fields['state']._description_selection(self.env)}
        for line in self.filtered(lambda transfer: transfer.state not in ['confirm', 'draft']):
            raise UserError(_('You cannot delete a movement which is in "%s "state.') % (state_description_values.get(line.state),))
        return super(MovementMain, self).unlink()

    @api.onchange('employee_id')
    def admin_check(self):
        for records in self:
            if self.sudo().env.user.has_group('misl_movement.misl_movement_admin') or self.sudo().env.user.has_group('misl_movement.misl_movement_manager') or self.sudo().env.user.has_group('base.group_erp_manager'):
                records.admin_check_compute = True
            else:
                records.admin_check_compute = False

    def _compute_user_can_approve(self):
        for rec in self:
            can_approve = (
                self.env.user
                in rec.sudo().stage_id.mapped("user_ids")
                or self.env.user.has_group("base.group_erp_manager")
                or self.env.user.has_group("base.group_system")
            )

            Employee = self.env.user.employee_id
            if Employee:
                supervisor_can_approve = rec.stage_id.supervisor_can_approve and rec.parent_id.id == Employee.id

                Department = rec.employee_id.department_id
                dept_head_can_approve = rec.stage_id.department_head_can_approve and Department and Department.manager_id and Department.manager_id.id == Employee.id
                can_approve = can_approve or supervisor_can_approve or dept_head_can_approve
            rec.sudo().user_can_approve = can_approve

    # def _send_mail(self, emails: list = [], responsible: bool = True, template: str = 'movement_approval_mail'):
    #     if responsible:
    #         for line in self.sudo().stage_id.approval_template_ids:
    #             emails += line.user_ids.mapped(lambda s: f'"{s.name}" <{s.login}>')
    #             emails += line.group_ids.users.mapped(lambda s: f'"{s.name}" <{s.login}>')
    #         if self.stage_id.supervisor_can_approve and self.parent_id and self.parent_id.user_id:
    #             parent = self.parent_id.user_id
    #             emails.append(f'"{parent.name}" <{parent.login}>')
    #         if self.stage_id.department_head_can_approve and self.department_id and self.department_id.manager_id and self.department_id.manager_id.user_id:
    #             head = self.department_id.manager_id.user_id
    #             emails.append(f'"{head.name}" <{head.login}>')
    #     EmailTemplate = self.env.ref(f"misl_movement.{template}")
    #     EmailTemplate.sudo().write({"email_to": ','.join(set(emails))})
    #
    #     url = f"web#id={self.id}&view_type=form&model="
    #     type = dict(self._fields["type"].selection).get(self.type)
    #
    #     _logger.info(f"Sending movement email to {emails}")
    #     EmailTemplate.with_context(url=url, type=type).sudo().send_mail(self.id, force_send=True)

    def _send_mail(self, emails: list = [], responsible: bool = True, template: str = 'movement_approval_mail'):
        if responsible:
            for line in self.sudo().stage_id:
                emails += line.user_ids.mapped(lambda s: f'"{s.name}" <{s.login}>')
                # emails += line.group_ids.users.mapped(lambda s: f'"{s.name}" <{s.login}>')
            if self.stage_id.supervisor_can_approve and self.parent_id and self.parent_id.user_id:
                parent = self.parent_id.user_id
                emails.append(f'"{parent.name}" <{parent.login}>')
            if self.stage_id.department_head_can_approve and self.department_id and self.department_id.manager_id and self.department_id.manager_id.user_id:
                head = self.department_id.manager_id.user_id
                emails.append(f'"{head.name}" <{head.login}>')
        EmailTemplate = self.env.ref(f"misl_movement.{template}")
        EmailTemplate.sudo().write({"email_to": ','.join(set(emails))})

        url = f"web#id={self.id}&view_type=form&model="
        type = dict(self._fields["type"].selection).get(self.type)

        _logger.info(f"Sending movement email to {emails}")
        EmailTemplate.with_context(url=url, type=type).sudo().send_mail(self.id, force_send=True)

    def confirm(self):
        for record in self:
            if record.to_time:
                record.sudo().write({"state": "confirm"})
                record.sudo()._send_mail(emails=[], responsible=True, template='movement_approval_mail')
            else:
                raise ValidationError(_("Invalid Fields: To Time \nReason: To Time field required to confirm your movement"))

    def approve(self):
        for records in self:
            if self.env.user == records.employee_id.user_id:
                raise UserError(_('You cannot approve your own movement request.'))

            approval_config = self.env["approval.config"].search(
                [("approval_type", "=", 'move')], limit=1
            )
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = records.stage_id.sequence

            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',
                limit=1  # Get only the next immediate stage
            )

            is_final_approval = False if next_stage else True

            # Update record based on whether it's final approval or not
            update_vals = {}

            if is_final_approval:
                # This is the final approval - don't change stage_id, just update state
                update_vals = {
                    "state": "approved",
                    # Don't change stage_id for final approval
                }
                records.sudo()._send_mail(emails=[], responsible=True,
                                          template="movement_final_approved_notification_mail")

                # Send confirmation mail to employee
                emails = [
                    records.employee_id.work_email or
                    (records.employee_id.user_id and records.employee_id.user_id.login)
                ]
                valid_emails = [email for email in emails if email]

                if valid_emails:
                    records.sudo()._send_mail(
                        emails=valid_emails,
                        responsible=False,
                        template="movement_confirmation_mail"
                    )

                # Create attendance data
                from_date = records.from_time
                delta = timedelta(days=1)
                create_vals = []

                if records.to_time:
                    while from_date <= records.to_time:
                        create_vals.append({
                            'source': records.type,
                            'employee_id': records.employee_id.id,
                            'check_in': from_date,
                        })
                        check_in = datetime.combine(from_date.date(), records.to_time.time())
                        create_vals.append({
                            'source': records.type,
                            'employee_id': records.employee_id.id,
                            'check_in': check_in,
                        })
                        from_date += delta
                else:
                    create_vals.append({
                        'source': records.type,
                        'employee_id': records.employee_id.id,
                        'check_in': from_date,
                    })

                self.env["attendance.data"].sudo().create(create_vals)
            else:
                # This is not the final approval - move to next stage
                update_vals = {
                    "state": "confirm",
                    "stage_id": next_stage.id,
                }
                records.sudo()._send_mail(emails=[], responsible=True, template='movement_approval_mail')

            records.sudo().write(update_vals)

    def action_mov_cancel(self):
        for records in self:
            if records.state == 'approved':
                raise ValidationError("You cannot cancel movement in 'Done' stage")
            records.state = 'cancel'
            records.sudo()._send_mail(emails=[self.employee_id.work_email], responsible=False, template="movement_rejection_mail")

    def name_get(self):
        return [(rec.id, f"Movement For {rec.employee_id.name} : {rec.movement_hours}") for rec in self]

    @api.constrains('from_time', 'to_time')
    def _check_validity_check_in_check_out(self):
        for records in self:
            if records.from_time and records.to_time:
                if records.to_time < records.from_time:
                    raise exceptions.ValidationError(_('"To time" cannot be earlier than "From" time.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('movement.movement') or '/'
            # if not vals.get('stage_id', 0):
            #     vals['stage_id'] = self.env["approval.config"].search([("approval_type", "=", 'move')], limit=1).id
        res = super(MovementMain, self).create(vals_list)
        return res
