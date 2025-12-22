# -*- coding: utf-8 -*-
from datetime import datetime
import calendar
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class BloodGroup(models.Model):
    _name = "misl.bloodgroup"
    _description = "Blood Group"

    name = fields.Char(string="Name")


class Reference(models.Model):
    _name = "misl.reference"
    _description = "Employee Reference"
    _rec_name = "employee_id"

    name = fields.Char(string="Name")
    employee_id = fields.Many2one("hr.employee", store=True)
    company_id = fields.Many2one(
        "res.company",
        "Company",
        default=lambda self: self.env["res.company"]._company_default_get(
            "misl.punishments"
        ),
        store=True,
    )
    department_id = fields.Many2one(
        "hr.department", "Department", related="employee_id.department_id", store="True"
    )
    is_internal = fields.Boolean(string="Internal Reference", default=False)
    # TODO: maybe related field employee_id.identification_id
    nid = fields.Char(string="N.ID/B.ID")

    ex_name = fields.Char(
        string="Name",
    )
    ex_phone = fields.Char(
        string="Phone",
    )
    ex_relation = fields.Char(
        string="Relation",
    )
    ex_address = fields.Char(
        string="Address",
    )
    ref_name = fields.Char(string="Name", compute="_compute_ref_name")
    self_emp = fields.Boolean("Self Employee", default=False)

    @api.depends("is_internal")
    def _compute_ref_name(self):
        for rec in self:
            rec.ref_name = rec.ref_employee_id.name if rec.is_internal else rec.ex_name

    ref_employee_id = fields.Many2one(
        "hr.employee", string="Internal Reference", store=True
    )
    ref_number = fields.Char(string="Contact Number")
    relation = fields.Char(string="Relation")

    identification_id = fields.Char(
        related="ref_employee_id.identification_id", store=True
    )
    old_empid = fields.Char(related="ref_employee_id.old_empid")


class Nominee(models.Model):
    _name = "misl.employee.nominee"
    _description = "Employee Nominee"
    _rec_name = "employee_id"

    employee_id = fields.Many2one("hr.employee", string="Employee", store=True)
    name = fields.Char(string="Nominee Name")
    contact = fields.Char(string="Contact Number")
    address = fields.Char(string="Address")
    relation = fields.Char(string="Relation with Employee")
    country_id = fields.Many2one("res.country", "Country")
    nid = fields.Char(string="Nominees NID")
    percentage = fields.Float(string="% of Benefit.")
    self_emp = fields.Boolean("Self Employee", default=False)


class Education(models.Model):
    _name = "misl.education"
    _description = "Education"
    _rec_name = "institute"

    institute = fields.Char(string="Institute")
    country_id = fields.Many2one("res.country", "Country")
    degree = fields.Char(string="Name of Degree")
    study_field = fields.Char(string="Field of Study")
    employee_id = fields.Many2one("hr.employee", string="Employee", store=True)

    from_date = fields.Date(string="From")
    to_date = fields.Date(string="To")
    result = fields.Char(string="CGPA/Grade")
    self_emp = fields.Boolean("Self Employee", default=False)


class Experience(models.Model):
    _name = "misl.work.experience"
    _description = "Work Experience"
    _rec_name = "position"

    position = fields.Char(string="Position")
    department = fields.Char(string="Department")
    organization = fields.Char(string="Organization")
    employee_id = fields.Many2one("hr.employee", string="Employee", store=True)

    from_date = fields.Date(string="From")
    to_date = fields.Date(string="To")
    duration = fields.Char(string="Duration of Experience")
    self_emp = fields.Boolean("Self Employee", default=False)


class Training(models.Model):
    _name = "misl.training"
    _description = "Employee Training"
    _rec_name = "title"

    title = fields.Char("Title")
    organization = fields.Char("Name of Organization")
    employee_id = fields.Many2one("hr.employee", "Employee", store=True)

    from_date = fields.Date("From")
    to_date = fields.Date("To")
    duration = fields.Char("Duration of Training")
    score = fields.Char(string="Training Score")
    self_emp = fields.Boolean("Self Employee", default=False)


class Punishments(models.Model):
    _name = "misl.punishments"
    _inherit = ['mail.thread', 'mail.activity.mixin', 'analytic.mixin']
    _description = "Employee Punishments"
    _rec_name = "employee_id"

    seq_name = fields.Char(
        string="Name",
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("misl.punishments"),
    )
    employee_id = fields.Many2one("hr.employee", "Employee")
    department_id = fields.Many2one(
        "hr.department", "Department", related="employee_id.department_id", store="True"
    )
    identification_id = fields.Char(
        string="NID", store=True, related="employee_id.identification_id"
    )
    emp_id = fields.Char(related="employee_id.emp_id", string="Employee ID")
    job_position = fields.Many2one(
        "hr.job", related="employee_id.job_id", readonly=True, string="Job Position"
    )
    requester = fields.Many2one(
        "res.users", string="Request By", default=lambda s: s.env.user.id
    )
    old_empid = fields.Char(
        string="Old Id", store=True, related="employee_id.old_empid"
    )
    company_id = fields.Many2one(
        "res.company", "Company", related="employee_id.company_id", store="True"
    )
    type_of = fields.Selection(
        [
            ("financial", "Financial"),
            ("suspend", "Suspend"),
            ("showcase", "Pending"),
            ("show_cause", "Show Cause"),
            ("warning", "Warning"),
        ],
        string="Type",
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirm", "Submitted"),
        ],
        string="State",
        default="draft",
        tracking=True,
        copy=False,
    )

    p_date = fields.Datetime(
        string="Date Requested", default=fields.Datetime.now, readonly=True
    )
    amount = fields.Char(string="Amount")
    from_date = fields.Date(string="From Date")
    to_date = fields.Date(string="To Date")
    answer = fields.Char(string="Answer")
    note = fields.Char(string="Note")

    @api.constrains("from_date", "to_date")
    def _check_validity_check_in_check_out(self):
        for rec in self:
            if rec.from_date and rec.to_date:
                if rec.to_date < rec.from_date:
                    raise ValidationError(
                        _('"To" time cannot be earlier than "From" time.')
                    )

    def unlink(self):
        state_description_values = {
            elem[0]: elem[1]
            for elem in self._fields["state"]._description_selection(self.env)
        }
        for line in self.filtered(lambda transfer: transfer.state not in ["draft"]):
            raise UserError(
                _('You cannot delete "Disciplinary Actions" which is in "%s" state.')
                % (state_description_values.get(line.state),)
            )
        return super(Punishments, self).unlink()

    def action_submit(self):
        for rec in self:
            rec.sudo().write({"state": "confirm"})

    def name_get(self):
        return [(rec.id, rec.employee_id.name) for rec in self]



    #################################################### Compute Period #######################################################################################

    def get_years():
        return [
            (str(i), str(i))
            for i in range(datetime.now().year - 3, datetime.now().year + 2)
        ]

    month = fields.Selection(
            [('1','January'),('2','February'),('3','March'),('4','April'),('5','May'),('6','June'),
            ('7','July'),('8','August'),('9','September'),('10','October'),('11','November'),
            ('12','December'),],string="Month")
    
    year = fields.Selection(get_years(), string='Year')



    @api.onchange('month','year')
    def compute_period(self):
        onchange_vals = {}
        for rec in self:
            conf_start_date = self.env['ir.config_parameter'].sudo().get_param('salary.advance.start_date')
            conf_start_month = self.env['ir.config_parameter'].sudo().get_param('salary.advance.start_month')

            conf_end_date = self.env['ir.config_parameter'].sudo().get_param('salary.advance.end_date')
            conf_end_month = self.env['ir.config_parameter'].sudo().get_param('salary.advance.end_month')


            if rec.year and rec.month and conf_start_date and conf_start_month:

                if conf_start_month == 'previous':
                    if rec.month == '1':
                        start_month = 12
                        start_year = int(rec.year) - 1
                    else:
                        start_month = int(rec.month) - 1
                        start_year = int(rec.year)

                elif conf_start_month == 'current':
                    start_month = int(rec.month) 
                    start_year = int(rec.year)

                days_in_start_month = calendar.monthrange(start_month, start_month)[1]
                if int(conf_start_date) > days_in_start_month:
                    conf_start_date = str(days_in_start_month)

                period_start_str = conf_start_date + '-' + str(start_month)  + '-' + str(start_year)
                period_start_date = datetime.strptime(period_start_str, "%d-%m-%Y").date()


                rec.from_date = period_start_date.replace(day=int(conf_start_date))



            if rec.year and rec.month and conf_end_date and conf_end_month:

                if conf_end_month == 'next':
                    if rec.month == '12':
                        end_month = 1
                        end_year = int(rec.year) + 1
                    else:
                        end_month = int(rec.month) + 1
                        end_year = int(rec.year)

                elif conf_end_month == 'current':
                    end_month = int(rec.month)
                    end_year = int(rec.year)

                
                days_in_end_month = calendar.monthrange(end_year, end_month)[1]
                if int(conf_end_date) > days_in_end_month:
                    conf_end_date = str(days_in_end_month)

                period_end_str = conf_end_date + '-' + str(end_month)  + '-' + str(end_year)
                period_end_date = datetime.strptime(period_end_str, '%d-%m-%Y')
                


                rec.to_date = period_end_date.replace(day=int(conf_end_date))

                vals = {'from_date' : rec.from_date, 'to_date' : rec.to_date}
   
                return vals

    @api.model_create_multi
    def create(self, vals_list):
        res_id = super(Punishments, self).create(vals_list)
        if vals_list.get('type_of') == 'financial':
            res_id.from_date = res_id.compute_period()['from_date']
            res_id.to_date = res_id.compute_period()['to_date']
        return res_id

