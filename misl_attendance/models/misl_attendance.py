# -*- coding: utf-8 -*-
import logging

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class MislAttendance(models.Model):
    _name = "misl.attendance"
    _description = "MISL Attendance"
    _order = "date DESC"

    _sql_constraints = [
        (
            "uniq_attendance",
            "unique(employee_id, date)",
            "Employees attendance must be unique per day",
        ),
    ]

    date = fields.Date(required=True, index=True)
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True, store=True, ondelete='cascade',
                                  index=True)

    # general information
    day = fields.Char()
    name = fields.Char(related="employee_id.name", store=True)
    emp_id = fields.Char(related="employee_id.emp_id", string="Employee ID", store=True)
    department_id = fields.Many2one(related="employee_id.department_id", store=True, index=True)
    company_id = fields.Many2one(related="employee_id.company_id", store=True, index=True)

    # working shift information
    working_shift_id = fields.Many2one("resource.calendar", string="Working Shift", required=True)
    attendance_computed_at = fields.Datetime(related="working_shift_id.attendance_computed_at", store=True)
    is_grace_allowed = fields.Boolean(related="working_shift_id.is_grace_allowed", store=True)
    grace_minute_late = fields.Integer(related="working_shift_id.grace_minute_late", store=True)
    grace_minute_early = fields.Integer(related="working_shift_id.grace_minute_early", store=True)
    tz = fields.Selection(related="working_shift_id.tz", store=True)

    # expected attendance
    expected_check_in = fields.Float(store=True)
    expected_check_out = fields.Float(store=True)
    expected_worked_hours = fields.Float(compute="_compute_expected_shift", store=True)

    expected_check_in2 = fields.Float(store=True)
    expected_check_out2 = fields.Float(store=True)
    expected_worked_hours2 = fields.Float(compute="_compute_expected_shift", store=True)

    is_night_shift = fields.Boolean(default=False)

    # hoiday, leave, punishment
    holiday_id = fields.Many2one("resource.calendar.leaves", string="Holiday")
    leave_id = fields.Many2one("hr.leave", string="Leave")
    leave_type = fields.Many2one(related="leave_id.holiday_status_id", string="Leave Type", store=True)
    punishment_id = fields.Many2one("misl.punishments", string="Suspend")

    day_type = fields.Selection(
        [
            ("work", "Work Day"),
            ("weekend", "Weekend"),
            ("holiday", "Holiday"),
            ("leave", "Leave"),
            ("unpaid_leave", "Unpaid Leave"),
            ("suspend", "Suspend"),
        ],
        string="Day Type",
        store=True,
        compute="_compute_expected_shift"
    )

    # attendance information
    attendance_data_ids = fields.One2many("attendance.data", "attendance_id", string="Attendance Raw Data", store=True)

    check_in = fields.Float(string="Check In", compute="_compute_check_in_check_out", store=True)
    check_out = fields.Float(string="Check Out", compute="_compute_check_in_check_out", store=True)
    check_in2 = fields.Float(string="Check In 2", compute="_compute_check_in_check_out", store=True)
    check_out2 = fields.Float(string="Check Out 2", compute="_compute_check_in_check_out", store=True)

    late_by = fields.Float(compute="_compute_late_by_early_by", store=True)
    early_by = fields.Float(compute="_compute_late_by_early_by", store=True)

    single_punch = fields.Boolean(compute="_compute_attendance", store=True, readonly=True)
    worked_hours = fields.Float(compute="_compute_attendance", string="Worked Hours", readonly=True, store=True)
    worked_hours2 = fields.Float(compute="_compute_attendance", string="Worked Hours 2", readonly=True, store=True)
    worked_hours_diff = fields.Float(compute="_compute_attendance", string="Worked Hours Difference", readonly=True,
                                     store=True)
    overtime = fields.Float(compute="_compute_attendance", store=True)

    state = fields.Selection(
        [
            ("present", "Present"),
            ("absent", "Absent"),
            ("weekend", "Weekend"),
            ("holiday", "Holiday"),
            ("leave", "Leave"),
            ("unpaid_leave", "Unpaid Leave"),
            ("movement", "Movement"),
            ("suspend", "Suspend"),
            ("wfh", "Work From Home"),
            ("work", "Work Day"),
        ],
        string="Status",
        compute="_compute_attendance",
        store=True,
    )
    active = fields.Boolean(related="employee_id.active", store=True)

    overtime_approve = fields.Boolean(string="Approved OT", default=False)

    def approve_ot(self):
        for record in self:
            if record.overtime > 0:  # Ensure there's overtime before approving
                record.overtime_approve = True

    @api.constrains('check_in', 'check_out')
    def _check_validity_check_in_check_out(self):
        """ verifies if check_in is earlier than check_out. """
        for attendance in self:
            if attendance.check_in and attendance.check_out:
                if attendance.check_out < attendance.check_in:
                    raise ValidationError(_('"Check Out" time cannot be earlier than "Check In" time.'))

    @api.depends("attendance_computed_at", "day_type")
    def _compute_expected_shift(self):
        for rec in self:
            if rec.day_type != 'work':
                rec.expected_worked_hours = None
                rec.expected_worked_hours2 = None
            else:
                rec.expected_worked_hours = rec.expected_check_out - rec.expected_check_in
                rec.expected_worked_hours2 = rec.expected_check_out2 - rec.expected_check_in2

            if rec.punishment_id:
                rec.day_type = 'suspend'
            elif rec.leave_id and rec.leave_id.bridge_shift_relation:
                if rec.leave_id.is_unpaid_leave or rec.leave_id.holiday_status_id.is_unpaid_leave:
                    rec.day_type = 'unpaid_leave'
                else:
                    rec.day_type = 'leave'
            elif rec.holiday_id:
                rec.day_type = 'holiday'
            elif not rec.expected_check_in:
                rec.day_type = 'weekend'
            elif rec.leave_id:
                rec.day_type = 'leave'
            else:
                rec.day_type = 'work'

    @api.depends("attendance_data_ids", "attendance_data_ids.check_in", "attendance_computed_at")
    def _compute_check_in_check_out(self):
        for rec in self:
            # compute check in check out
            if rec.attendance_data_ids:
                rec.check_in = min(rec.attendance_data_ids.mapped('check_in_time'))
                rec.check_out = max(rec.attendance_data_ids.mapped('check_in_time'))
            else:
                rec.check_in = None
                rec.check_out = None
            rec.check_in2 = None
            rec.check_out2 = None

    @api.depends("grace_minute_late", "grace_minute_early", "day_type", "check_in", "check_out",
                 "attendance_computed_at")
    def _compute_late_by_early_by(self):
        for rec in self:
            if rec.day_type != 'work' or rec.single_punch:
                rec.late_by = None
                rec.early_by = None
                continue
            # compute attendance report
            late_grace = rec.grace_minute_late / 60.0 if rec.grace_minute_late else 0
            early_grace = rec.grace_minute_early / 60.0 if rec.grace_minute_early else 0
            rec.late_by = max(0, (rec.check_in - rec.expected_check_in - late_grace))
            rec.early_by = max(0, (rec.expected_check_out - rec.check_out - early_grace))

    @api.depends("working_shift_id.is_grace_allowed", "check_in", "check_out", "day_type", "expected_check_in",
                 "expected_check_out", "expected_worked_hours", "attendance_computed_at")
    def _compute_attendance(self):
        for rec in self:
            # compute state
            if rec.day_type == 'work':
                if rec.check_in:
                    rec.state = 'wfh' if 'wfh' in rec.attendance_data_ids.mapped('source') else 'present'
                else:
                    rec.state = 'absent'
            else:
                rec.state = rec.day_type

            # compute attendance report
            if rec.check_in and rec.day_type == 'work':
                rec.single_punch = rec.check_in == rec.check_out
                rec.worked_hours = rec.check_out - rec.check_in
                rec.worked_hours_diff = None if rec.single_punch else rec.worked_hours - rec.expected_worked_hours
                if rec.worked_hours > rec.expected_worked_hours:
                    rec.overtime = rec.worked_hours - rec.expected_worked_hours
                else:
                    rec.overtime = 0.0
            else:
                rec.single_punch = False
                rec.worked_hours = None
                rec.worked_hours_diff = None
                rec.overtime = None

            if rec.check_in2 and rec.day_type == 'work':
                rec.worked_hours2 = rec.check_out2 - rec.check_in2
            else:
                rec.worked_hours2 = None

    def _select_attendance_data_query(self):
        select_query = """SELECT
                a.id "id",
                d.check_in "check_in",
                d.check_out "check_out",
                a.expected_worked_hours "expected_worked_hours",
                CASE
                    WHEN a.day_type <> 'work' THEN a.day_type
                    WHEN d.check_in IS NULL THEN 'absent'
                    WHEN d.src = true THEN 'wfh'
                    ELSE 'present'
                END "state",
                CASE
                    WHEN a.day_type <> 'work' THEN false
                    WHEN d.check_in IS NOT NULL AND d.check_in = d.check_out THEN true
                END "single_punch",
                CASE
                    WHEN a.day_type <> 'work' OR d.check_in IS NULL THEN NULL
                    ELSE d.check_out - d.check_in
                END "worked_hours",
                CASE
                WHEN a.day_type <> 'work' OR d.check_in IS NULL THEN NULL
                WHEN (d.check_out - d.check_in) > a.expected_worked_hours 
                    THEN (d.check_out - d.check_in) - a.expected_worked_hours
                ELSE 0
                END "overtime",
                CASE
                    WHEN a.day_type <> 'work' OR d.check_in IS NULL THEN NULL
                    WHEN COALESCE(a.grace_minute_late, 0) > 0 AND (d.check_in - a.expected_check_in - a.grace_minute_late / 60.0) > 0 THEN (d.check_in - a.expected_check_in - a.grace_minute_late / 60.0)
                    WHEN d.check_in > a.expected_check_in THEN d.check_in - a.expected_check_in
                END "late_by",
                CASE
                    WHEN a.day_type <> 'work' OR d.check_out IS NULL THEN NULL
                    WHEN COALESCE(a.grace_minute_early, 0) > 0 AND (a.expected_check_out - d.check_out - a.grace_minute_early / 60.0) > 0 THEN (a.expected_check_out - d.check_out - a.grace_minute_early / 60.0)
                    WHEN a.expected_check_out > d.check_out THEN a.expected_check_out - d.check_out
                END "early_by"

            FROM misl_attendance AS a

            LEFT JOIN LATERAL
            (SELECT MIN(check_in_time) AS check_in, MAX(check_in_time) AS check_out, 'wfh' = ANY(array_agg(source)) AS src FROM attendance_data WHERE attendance_id = a.id) AS d
            ON a.id = a.id
        """

    def _get_update_query(self):
        update_query = """
        UPDATE misl_attendance att
        SET
            check_in = data.check_in,
            check_out = data.check_out,
            single_punch = data.single_punch,
            late_by = data.late_by,
            early_by = data.early_by,
            worked_hours = data.worked_hours,
            worked_hours_diff = data.worked_hours - data.expected_worked_hours,
            overtime = data.worked_hours - data.expected_worked_hours,
            state = data.state
        FROM data
        WHERE att.id = data.id
        """
        return update_query

    def compute_attendances(self, attendance_ids=None):
        """
        This method takes in a list of attendance ids and computes the attendance information for those attendance records.

        Arguments:

            self: The instance of the class calling this method.
            attendance_ids: List of integers representing the ids of the attendance records to be computed.

        Return:

            None

        Functionality:

            Checks if the attendance_ids list is empty, returns None if True.
            Constructs a SQL query using attendance_ids as input.
            Executes the SQL query and updates the attendance records with computed values.
            Logs the progress and errors, commits or rolls back the changes depending on the success of the query.
        """
        if not attendance_ids:
            return
        select_query = self._select_attendance_data_query()
        update_query = self._get_update_query()
        compute_attendance_query = """
        WITH data AS (
            
            {select_query}
            {domain}
        )
        {update_query}
        """

        try:
            _logger.info("Starting attendance computation")
            n = 300
            list_of_ids = [attendance_ids[i:i + n] for i in range(0, len(attendance_ids), n)]
            for ids in list_of_ids:
                domain = f"WHERE a.id IN ({','.join(str(id) for id in ids if id)})"

                self.env.cr.execute(compute_attendance_query.format(domain=domain, select_query=select_query,
                                                                    update_query=update_query))
                self.env.cr.commit()
                _logger.info(f"{len(ids)} attendances are computed")
        except Exception as e:
            self.env.cr.rollback()
            _logger.error("Rollback attendance computation")
            _logger.exception(e)
            _logger.info("Using ORM to compute attendances...")
            records = self.sudo().browse(attendance_ids)
            for rec in records:
                rec._compute_expected_shift()
                rec._compute_check_in_check_out()
            _logger.info("Done ORM attendance computation")
        finally:
            self.env.cr.flush()
            _logger.info("Done attendance computation")

    def _get_query(self):
        """
        Description:
        This query generates a report of the attendance of employees for a specified date range. It provides details such as the employee name, date, day, employee ID, working shift ID, leave ID, punishment ID, holiday ID, active status, company ID, department ID, grace period details, expected check-in and check-out time, expected worked hours, shift type (day/night), day type (work/weekend/leave/holiday/suspend), and leave type.

        Input Parameters:

            {from_date}: The start date for the report in 'YYYY-MM-DD' format.
            {to_date}: The end date for the report in 'YYYY-MM-DD' format.
            {emp}: The employee ID for which the report needs to be generated.

        Output:
        The output of the query is a list of attendance records for the specified date range and employee, containing the details mentioned above.

        Note: This function is a private method of a class and is not intended to be used outside of the class.
        """

        query = """
            SELECT DISTINCT on(E.id, D.date)
                E.name "name",

                D.date "date",
                to_char(D.date, 'Day') "day",

                E.id "employee_id",
                E.resource_calendar_id "working_shift_id",
                L.id "leave_id",
                P.id "punishment_id",
                H.id "holiday_id",
                true "active",

                E.emp_id "emp_id",
                E.company_id "company_id",
                {select_operating_unit}
                E.department_id "department_id",

                R.is_grace_allowed "is_grace_allowed",
                R.grace_minute_late "grace_minute_late",
                R.grace_minute_early "grace_minute_early",
                R.tz "tz",

                rc.check_in[1] "expected_check_in",
                rc.check_out[1] "expected_check_out",
                rc.check_in[2] "expected_check_in2",
                rc.check_out[2] "expected_check_out2",

                rc.check_out[1] - rc.check_in[1] "expected_worked_hours",
                rc.check_out[2] - rc.check_in[2] "expected_worked_hours2",

                CASE
                    WHEN rc.day_period[1] = 'night' OR rc.day_period[2] = 'night' THEN true
                    ELSE false
                END "is_night_shift",

                CASE
                    WHEN P.id IS NOT NULL THEN 'suspend'
                    WHEN L.id IS NOT NULL AND L.bridge_shift_relation = true AND L.is_unpaid_leave = true THEN 'unpaid_leave'
                    WHEN L.id IS NOT NULL AND L.bridge_shift_relation = true THEN 'leave'
                    WHEN H.id IS NOT NULL THEN 'holiday'
                    WHEN rc.check_in IS NULL THEN 'weekend'
                    WHEN L.id IS NOT NULL AND L.is_unpaid_leave = true THEN 'unpaid_leave'
                    WHEN L.id IS NOT NULL THEN 'leave'
                    ELSE 'work'
                END "day_type",

                L.holiday_status_id "leave_type"
            FROM
                (SELECT date::DATE from generate_series({from_date}, {to_date}, INTERVAL '1' DAY) date)D

                CROSS JOIN LATERAL
                (SELECT id, emp_id, name, department_id, {operating_unit} company_id, resource_calendar_id, active FROM hr_employee WHERE {emp} active = true AND first_contract_date::DATE <= D.date AND contract_id IS NOT NULL) AS E

                LEFT JOIN resource_calendar R
                ON D.date = D.date AND E.id = E.id AND R.id = E.resource_calendar_id

                LEFT JOIN hr_leave L
                ON E.id = L.employee_id AND D.date BETWEEN ((L.date_from AT TIME ZONE 'UTC') AT TIME ZONE R.tz)::DATE AND ((L.date_to AT TIME ZONE 'UTC') AT TIME ZONE R.tz)::DATE AND L.state = 'validate'

                LEFT JOIN misl_punishments P
                ON E.id = P.employee_id AND D.date BETWEEN P.from_date AND P.to_date AND P.state = 'confirm' AND P.type_of = 'suspend'

                LEFT JOIN LATERAL
                (SELECT * FROM resource_calendar_leaves WHERE D.date BETWEEN ((date_from AT TIME ZONE 'UTC') AT TIME ZONE R.tz)::DATE AND ((date_to AT TIME ZONE 'UTC') AT TIME ZONE R.tz)::DATE AND company_id = E.company_id AND resource_id IS NULL AND (calendar_id IS NULL OR calendar_id = R.id) LIMIT 1)H
                ON D.date BETWEEN ((H.date_from AT TIME ZONE 'UTC') AT TIME ZONE R.tz)::DATE AND ((H.date_to AT TIME ZONE 'UTC') AT TIME ZONE R.tz)::DATE AND E.id = E.id

                LEFT JOIN LATERAL
                (SELECT
                array_agg(hour_from ORDER BY hour_from) AS check_in,
                array_agg(hour_to ORDER BY hour_from) AS check_out,
                array_agg(day_period ORDER BY hour_from) AS day_period
                FROM resource_calendar_attendance
                WHERE calendar_id = R.id AND dayofweek = MOD((EXTRACT('dow' FROM D.date) + 6)::INTEGER, 7)::TEXT AND hour_from IS NOT NULL) AS rc
                ON D.date = D.date AND E.id = E.id

                LEFT JOIN misl_attendance A
                ON D.date = A.date AND E.id = A.employee_id

            WHERE A.id IS NULL OR (A.id IS NOT NULL AND (A.working_shift_id <> R.id OR (L.id IS NOT NULL AND A.leave_id IS NULL) OR (L.id IS NULL AND A.leave_id IS NOT NULL) OR (H.id IS NOT NULL AND A.holiday_id IS NULL) OR (H.id IS NULL AND A.holiday_id IS NOT NULL) OR (P.id IS NOT NULL AND A.punishment_id IS NULL)))
            """
        return query

    def _get_sync_query(self):
        sync_query = """
                    BEGIN;

                    LOCK TABLE misl_attendance IN SHARE MODE;

                    INSERT INTO misl_attendance (name, date, day, employee_id, working_shift_id, leave_id, punishment_id, holiday_id, active, emp_id,company_id, {ins_operating_unit} department_id, is_grace_allowed, grace_minute_late, grace_minute_early, tz, expected_check_in, expected_check_out, expected_check_in2, expected_check_out2, expected_worked_hours, expected_worked_hours2, is_night_shift, day_type, leave_type)
                    {select_query}
                    ON CONFLICT (date, employee_id)
                    DO UPDATE
                    SET
                        working_shift_id = EXCLUDED.working_shift_id,
                        leave_id = EXCLUDED.leave_id,
                        punishment_id = EXCLUDED.punishment_id,
                        holiday_id = EXCLUDED.holiday_id,
                        expected_check_in = EXCLUDED.expected_check_in,
                        expected_check_out = EXCLUDED.expected_check_out,
                        expected_check_in2 = EXCLUDED.expected_check_in2,
                        expected_check_out2 = EXCLUDED.expected_check_out2,
                        expected_worked_hours = EXCLUDED.expected_worked_hours,
                        expected_worked_hours2 = EXCLUDED.expected_worked_hours2,
                        is_night_shift = EXCLUDED.is_night_shift,
                        day_type = EXCLUDED.day_type

                    RETURNING id, id
                    """
        return sync_query

    def sync(self, from_date=None, to_date=None, employee_id=None, prev_day=7, operating_unit: str = ""):
        """
        This function creates or updates attendance records in the 'misl_attendance' table for the given date range and
        employee(s). It takes the following arguments:

        Args:
            from_date (datetime.date, optional): The start date of the date range for which attendance records should be
            created/updated. Defaults to None.

            to_date (datetime.date, optional): The end date of the date range for which attendance records should be
            created/updated. Defaults to None.

            employee_id (int, optional): The employee ID for which attendance records should be created/updated. Defaults
            to None.

            prev_day (int, optional): The number of days prior to the current date for which attendance records should be
            created/updated. Defaults to 7.

        Returns:
            None

        Note:
        The function does not return any value, but it creates/updates attendance records in the 'misl_attendance' table based on the provided arguments. The function also logs various messages related to the creation/updation of attendance records.
        """

        query = self._get_sync_query()
        ids = []
        try:
            _logger.info("Creating/Updating attendances")

            if from_date and not to_date:
                to_date = from_date
            from_date = (
                f"'{from_date.strftime('%Y-%m-%d')}'::DATE"
                if from_date
                else f"(CURRENT_DATE - INTERVAL '{prev_day}' DAY)::DATE"
            )
            to_date = (
                f"'{to_date.strftime('%Y-%m-%d')}'::DATE"
                if to_date
                else "(CURRENT_DATE + INTERVAL '1' MONTH)::DATE"
            )
            emp = f"id = {employee_id} AND" if employee_id else ""

            select_operating_unit = (
                f"E.{operating_unit} AS {operating_unit}," if operating_unit else ""
            )
            ins_operating_unit = f"{operating_unit}," if operating_unit else ""
            select_query = self._get_query().format(
                from_date=from_date,
                to_date=to_date,
                select_operating_unit=select_operating_unit,
                operating_unit=ins_operating_unit,
                emp=emp,
            )
            self.env.cr.execute(
                query.format(
                    select_query=select_query, ins_operating_unit=ins_operating_unit
                )
            )

            ids = [row[0] for row in self.env.cr.fetchall() if row[0]]
            self.env.cr.commit()

            self.env.cache.clear()
            _logger.info(f"{len(ids)} attendances are created/updated")
        except Exception as e:
            self.env.cr.rollback()
            _logger.error("Rollback creating/updating attendances")
            _logger.exception(e)
        finally:
            self.env.cr.flush()
            _logger.info("Created and/or Updated attendances")
            self.env["attendance.data"].sudo().sync()
            self.sudo().compute_attendances(attendance_ids=ids)
            _logger.info("Done sync attendances")

    # the following function used in leave bridge calculation, module: misl_leave
    def update_or_create_attendance(self, from_date=None, to_date=None, employee_id=None, prev_day=7,
                                    operating_unit: str = ""):
        """
        Description: This function creates or updates attendance records for employees based on given parameters like dates and employee IDs.

        Parameters:

            self: The object of the current class, which is passed as the first parameter to instance methods in Python.
            from_date (optional): A datetime object representing the starting date of the attendance records to be created or updated. If not provided, attendance records for the past 7 days are considered.
            to_date (optional): A datetime object representing the ending date of the attendance records to be created or updated. If not provided, attendance records for the next month are considered.
            employee_id (optional): An integer representing the ID of the employee whose attendance records are to be created or updated. If not provided, attendance records for all employees are considered.
            prev_day (optional): An integer representing the number of days to consider for attendance records if the from_date parameter is not provided. The default value is 7.

        Returns: A list of attendance records that have been created or updated.

        Functionality:

            The function first checks if the from_date parameter is provided and the to_date parameter is not provided. If so, it sets the to_date parameter to the from_date parameter.
            The function then constructs SQL queries based on the given parameters and executes them using the self.env.cr.execute() method.
            The function retrieves the results of the query using self.env.cr.dictfetchall() method and loops through each record.
            For each record, the function checks if an attendance record already exists for the employee on the given date. If so, it updates the existing record, otherwise, it creates a new attendance record.
            The function logs the actions performed and returns a list of attendance records that have been created or updated.
        """
        records = []
        try:
            if from_date and not to_date:
                to_date = from_date
            from_date = f"'{from_date.strftime('%Y-%m-%d')}'::DATE" if from_date else f"(CURRENT_DATE - INTERVAL '{prev_day}' DAY)::DATE"
            to_date = f"'{to_date.strftime('%Y-%m-%d')}'::DATE" if to_date else "(CURRENT_DATE + INTERVAL '1' MONTH)::DATE"
            emp = f"id = {employee_id} AND" if employee_id else ""

            select_operating_unit = f"e.{operating_unit} as {operating_unit}," if operating_unit else ""
            ins_operating_unit = f"{operating_unit}," if operating_unit else ""
            query = self._get_query().format(from_date=from_date, to_date=to_date,
                                             select_operating_unit=select_operating_unit,
                                             operating_unit=ins_operating_unit, emp=emp)
            self.env.cr.execute(query)
            res = self.env.cr.dictfetchall()

            for vals in res:
                record = self.sudo().search(
                    [('date', '=', vals.get('date')), ('employee_id', '=', vals.get('employee_id'))])
                if record:
                    record.sudo().write(vals)
                    _logger.info(
                        f"Attendance updated for employee {record.employee_id.name}[{record.employee_id.id}] - {record.date}")
                else:
                    record = self.sudo().create(vals)
                    _logger.info(
                        f"Attendance created for employee {vals.get('name')}[{vals.get('employee_id')}] - {vals.get('date')}")
                records.append(record)
        except Exception as e:
            _logger.exception(e)
        finally:
            _logger.info("Created and/or Updated attendances")
            return records
