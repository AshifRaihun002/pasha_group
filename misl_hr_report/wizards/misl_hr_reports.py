# -*- coding: utf-8 -*-

import logging
from datetime import datetime

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


_logger = logging.getLogger(__name__)


def get_years():
    return [
        (str(i), str(i))

        for i in range(datetime.now().year - 3, datetime.now().year + 2)
    ]


class AttendanceReport(models.TransientModel):
    """Transient Model to generate HR Attendance Report"""

    _name = "attendance.report.wizard"
    _description = "Attendance Report Wizard"

    report_time = fields.Selection(
        [
            ("month", "Month"),
            ("year", "Year"),
            ("date", "Date Range"),
        ],
        string="Report Time",
        default="month",
        required=True,
        help="Defines how a report will be generated(month-wise, year-wise or custom date-wise)",
    )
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
        default=str(datetime.today().month),
    )
    year = fields.Selection(
        get_years(), string="Year", default=str(datetime.now().year)
    )

    date_from = fields.Date(
        string="Start Date", default=datetime.today().replace(day=1).date()
    )
    date_to = fields.Date(string="End Date", default=datetime.today().date())

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )
    department_ids = fields.Many2many("hr.department", string="Departments")
    employee_ids = fields.Many2many(
        "hr.employee",
        domain="[('contract_id', '!=', False),('contract_id.active', '=', True),('active', '=', True)]",
        string="Employees",
        default=lambda s: s.env.user.employee_id,
        help="Select employees if you want to generate report for specific employee otherwise report generated for employees.",
    )
    printed_at = fields.Datetime(string="Report At", default=datetime.now(), readonly=True)
    group_by = fields.Selection(
        [("month", "Month"), ("employee", "Employee")],
        string="Page By",
        default="month",
        required=True,
        help="Defines how a report will be grouped (by month or employee)",
    )
    payroll_month = fields.Boolean(default=False, required=True)
    report_summary = fields.Boolean(default=False, required=True)

    pages = fields.Binary(
        compute="_compute_data",
        readonly=True,
    )
    status = fields.Binary(
        compute="_compute_data",
        readonly=True,
    )
    report_header_time = fields.Char(
        compute="_compute_data",
        readonly=True,
    )
    payroll_start_at = fields.Binary(
        compute="_compute_data",
        readonly=True,
    )
    payroll_th_date = fields.Binary(
        compute="_compute_data",
        readonly=True,
    )
    header = fields.Binary(
        compute="_compute_data",
        readonly=True,
    )

    # @api.onchange('report_time', 'group_by')
    # def _onchange_report_time_to_date(self):
    #     if self.report_time == 'date' and self.group_by == 'month':
    #         warning = {
    #             'title': 'Warning!',
    #             'message': _("Invalid field value - `Page By`. `Date Range` does not support Page By `Month`"),
    #             'type': 'warning',
    #         }
    #         return {'warning': warning}

    @api.onchange("company_id", "department_ids")
    def set_employee_domain(self):
        domain = [("contract_id", "!=", False), ("contract_id.active", "=", True)]
        dept_domain = []

        if self.company_id:
            domain.append(("company_id", "=?", self.company_id.id))
            dept_domain.append(("company_id", "=?", self.company_id.id))

        if self.department_ids:
            domain.append(("department_id", "in", self.department_ids.ids))

        return {"domain": {"employee_ids": domain, "department_ids": dept_domain}}

    def _get_payroll_start_at(self) -> int:
        conf = (
            self.env["attendance.report.config"]
            .sudo()
            .search([("company_id", "=", self.env.company.id)])
        )

        return (conf and conf.payroll_start_at) or 26

    def _get_date_domain(self) -> str:
        if self.payroll_month:
            payroll_start_at = (
                self._get_payroll_start_at() if self.payroll_month else 26
            )

            if self.report_time == "month":
                p_date = f"{self.year}-{self.month}-{payroll_start_at}"

                return f"date >= '{p_date}'::DATE - INTERVAL '1' MONTH AND date < '{p_date}'::DATE"

            if self.report_time == "year":
                p_date = f"{self.year}-12-{payroll_start_at}"

                return f"date >= '{p_date}'::DATE - INTERVAL '1' YEAR AND date < '{p_date}'::DATE"

        if self.report_time == "date":
            return (
                f"date >= '{self.date_from}'::DATE AND date <= '{self.date_to}'::DATE"
            )

        if self.report_time == "month":
            p_date = f"date_trunc('month','{self.year}-{self.month}-1'::DATE)"

            return f"date_trunc('month', date) = {p_date}"

        if self.report_time == "year":
            return f"extract(YEAR FROM date) = '{self.year}'::INT"

        return "date > CURRENT_DATE - INTERVAL '1' MONTH"

    def _get_attendance_data(self, domain: str = None):
        # get domain
        payroll_start_at = self._get_payroll_start_at()
        date_domain = self._get_date_domain()
        dept_domain, emp_domain = "", ""

        if self.department_ids:
            dept_domain = f"AND department_id IN ({','.join(str(x) for x in self.department_ids.ids)})"

        if self.employee_ids:
            emp_domain = f"AND employee_id IN ({','.join(str(x) for x in self.employee_ids.ids)})"
        else:
            emp_domain = f"AND employee_id IN ({','.join(str(x) for x in self.env['hr.employee'].search([]).ids)})"

        domain = f"{domain if domain else ''} company_id = {self.company_id.id} AND {date_domain} {dept_domain} {emp_domain}"

        # conditional query statement
        grp_month = """
            concat(EXTRACT(YEAR FROM date), '_', to_char(date, 'MM'), '__', to_char(date, 'Month'), extract(YEAR FROM date)) as month
            """
        if self.payroll_month:
            grp_month = """
                CASE
                    WHEN extract(DAY from date)::INT < {payroll_start_at} THEN CONCAT(EXTRACT(YEAR FROM date), '_', to_char(date, 'MM'), '__', to_char((date -  INTERVAL '1' MONTH), 'Mon'), '-', to_char(date, 'Mon'), ' ', EXTRACT(YEAR FROM date))
                    ELSE CONCAT(EXTRACT(YEAR FROM (date +  INTERVAL '1' MONTH)), '_', to_char((date +  INTERVAL '1' MONTH), 'MM'), '__', to_char(date, 'Mon'), '-', to_char((date +  INTERVAL '1' MONTH), 'Mon'), ' ', EXTRACT(YEAR FROM (date +  INTERVAL '1' MONTH)))
                END as month
                """.format(
                payroll_start_at=payroll_start_at
            )

        thead, th_day_gen = "", ""
        if (
            not self.report_summary
            and self.group_by == "month"
            or self.report_time == "month"
        ):
            th_day_gen = "jsonb_agg(substring(to_char(date, 'Dy') FOR 1) order by date) AS th_day,"
            thead = "jsonb_agg(DISTINCT th_date) as th_date, jsonb_agg(DISTINCT th_day) as th_day,"

        elif not self.report_summary and not self.report_time == "date":
            thead = "jsonb_agg(DISTINCT th_date) as th_date,"
        attendance_data, attendances = "", ""
        start_end, start_end_gen = "", ""
        # if not only summary
        if not self.report_summary:
            attendances = "'attendances', attendances,"
            # if not (self.group_by == "month" or self.report_time == "month"):
            start_end_gen = """
                MIN(date::DATE) as start_date,
                MAX(date::DATE) as end_date,
                """
            start_end = """
                'start_gap', EXTRACT(DAY FROM start_date) - 1,
                'end_gap', 31 - EXTRACT(DAY FROM end_date),
                """
            if self.payroll_month:
                start_end = """
                    'start_gap',
                    CASE
                        WHEN EXTRACT(DAY FROM start_date) < {payroll_start_at} THEN 31 - {payroll_start_at} + EXTRACT(DAY FROM start_date)
                        ELSE EXTRACT(DAY FROM start_date) - {payroll_start_at}
                    END,
                    'mid_gap',
                    CASE
                        WHEN EXTRACT(DAY FROM start_date) >= {payroll_start_at} THEN 31 - EXTRACT(DAY FROM (date_trunc('month', start_date) + INTERVAL '1 MONTH - 1 DAY')::date)
                        ELSE 0
                    END,
                    'end_gap', {payroll_start_at} - EXTRACT(DAY FROM end_date),
                    """.format(
                    payroll_start_at=payroll_start_at
                )

            attendance_data = """
                jsonb_agg(state order by date) AS attendances,
                {start_end_gen}
                {th_day}
                jsonb_agg(extract(DAY FROM date) order by date) AS th_date,
                """.format(
                th_day=th_day_gen, start_end_gen=start_end_gen
            )

        q = """
            WITH data AS (
                SELECT
                    concat_ws(' - ', name, emp_id::TEXT, employee_id::TEXT) as employee,
                    {grp_month},
                    {attendance_data}
                    COUNT(1) FILTER (WHERE state IN ('present', 'wfh')) AS p,
                    COUNT(1) FILTER (WHERE state = 'absent') AS a,
                    COUNT(1) FILTER (WHERE state = 'leave') AS l,
                    COUNT(1) FILTER (WHERE state = 'unpaid_leave') AS ul,
                    COUNT(1) FILTER (WHERE state = 'holiday') AS h,
                    COUNT(1) FILTER (WHERE state = 'wfh') AS m,
                    COUNT(1) FILTER (WHERE state = 'suspend') AS s,
                    COUNT(1) FILTER (WHERE late_by > 0 AND state IN ('present', 'wfh')) AS late,
                    COUNT(1) FILTER (WHERE early_by > 0 AND state IN ('present', 'wfh')) AS early,
                    SUM(late_by) AS late_by,
                    SUM(early_by) AS early_by,
                    SUM(overtime) AS overtime
                FROM misl_attendance
                where {domain}
                group by month, employee
                ORDER BY month, employee
            )
            SELECT
                {grp_by}, {thead}
                json_object_agg({second_grp_by}, jsonb_build_object(
                    {attendances}
                    {start_end}
                    'p', p,
                    'a', a,
                    'l', l,
                    'ul', ul,
                    'h', h,
                    'm', m,
                    's', s,
                    'late', late,
                    'early', early,
                    'late_by', COALESCE(late_by, 0),
                    'early_by', COALESCE(early_by, 0),
                    'overtime', COALESCE(overtime, 0)) ORDER BY {second_grp_by}) AS lines
            FROM data
            GROUP BY {grp_by}
            """

        format_vars = {
            "domain": domain,
            "grp_by": self.group_by,
            "second_grp_by": "employee" if self.group_by == "month" else "month",
            "grp_month": grp_month,
            "thead": "" if self.report_summary else thead,
            "attendance_data": "" if self.report_summary else attendance_data,
            "attendances": "" if self.report_summary else attendances,
            "start_end": "" if self.report_summary else start_end,
        }
        self._cr.execute(q.format(**format_vars))
        res = self._cr.dictfetchall()

        if res:
            return res

        raise ValidationError(
            _(
                "Attendance record not found!\nPlease change the filter/fields and try again"
            )
        )

    @api.depends("report_time")
    def _compute_data(self):
        """Return report data as a dictionary"""
        company = self.company_id
        header = {
            "name": company.name,
            "address": f"{company.street or ''} {company.street2 or ''}, {company.city or ''}, {company.zip or ''}, {company.country_id.name or ''}",
            "phone": company.phone,
            "email": company.email,
            "website": company.website,
        }
        report_time = ""

        if self.report_time == "month":
            month = dict(self._fields["month"].selection).get(self.month)

            if self.payroll_month:
                report_time = f"Payroll Month {month} {self.year}"
            else:
                report_time = f"{month} {self.year}"
        elif self.report_time == "year":
            report_time = f"Year {self.year}"
        elif self.report_time == "date":
            report_time = f"{self.date_from.strftime('%d/%m/%Y')} to {self.date_to.strftime('%d/%m/%Y')}"

        conf = (
            self.env["attendance.report.config"]
            .sudo()
            .search([("company_id", "=", self.company_id.id), ("active", "=", True)])
        )

        status = {
            "present": ["P", "#28a745"],
            "absent": ["A", "#dc3545"],
            "leave": ["L", "#EDA435"],
            "unpaid_leave": ["UL", "#EDA435"],
            "weekend": ["W", "#9664E8"],
            "holiday": ["H", "#9664E8"],
            "suspend": ["S", "#6c757d"],
            "wfh": ["WH", "#1D9CF7"],
        }

        if conf:
            status = {
                "present": [conf.present_code or "P", conf.present_color or "#28a745"],
                "absent": [conf.absent_code or "A", conf.absent_color or "#dc3545"],
                "leave": [conf.leave_code or "L", conf.leave_color or "#EDA435"],
                "unpaid_leave": [
                    conf.unpaid_leave_code or "UL",
                    conf.unpaid_leave_color or "#EDA435",
                ],
                "weekend": ["W", conf.holiday_color or "#9664E8"],
                "holiday": [conf.holiday_code or "H", conf.holiday_color or "#9664E8"],
                "suspend": [conf.suspend_code or "S", conf.suspend_color or "#6c757d"],
                "wfh": [
                    conf.movement_code or "WH",
                    conf.movement_color or "#1D9CF7",
                ],
            }

        attendance_data = self._get_attendance_data()
        payroll_start_at = self._get_payroll_start_at()
        payroll_th_date = list(range(payroll_start_at, 32)) + list(
            range(1, payroll_start_at)
        )

        for rec in self:
            rec.header = header
            rec.report_header_time = report_time
            rec.pages = attendance_data
            rec.status = status
            rec.payroll_start_at = payroll_start_at
            rec.payroll_th_date = payroll_th_date

    def print_preview(self, report_type: str = "qweb-html"):
        report = self.env.ref("misl_hr_report.misl_attendance_action_report")
        report.sudo().write({"report_type": report_type})
        self._compute_data()

        return report.report_action(self)

    def print_pdf(self):
        """Button object called when clicked on 'Print PDF'"""
        self.print_preview("qweb-pdf")
