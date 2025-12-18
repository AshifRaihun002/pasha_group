import logging
import pytz

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class AttendanceData(models.Model):
    _name = "attendance.data"
    _description = "Attendance Raw Data"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    _sql_constraints = [
        (
            "uniq_attendance_data",
            "unique(employee_id, check_in)",
            "Employees check in must be unique per employee",
        ),
    ]

    date = fields.Date(readonly=True)
    attendance_id = fields.Many2one("misl.attendance", string="Attendance", readonly=True)
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True, ondelete="cascade", index=True,
                                  tracking=True)

    device_id = fields.Many2one("device.config", string="Device Id", required=False, tracking=True)
    check_in = fields.Datetime(string="Check In", default=fields.Datetime.now, required=True, tracking=True)
    check_in_time = fields.Float(compute="_compute_check_in_time", store=True, readonly=True)
    source = fields.Selection(
        [("device", "Device"), ("personal_movement", "Personal Movement"), ("official_movement", "Official Movement"),
         ("wfh", "Work From Home"), ('manual', 'Manual'), ("app", "App")], default="device", string="Source",
        required=True, readonly=True
    )

    @api.depends('check_in')
    def _compute_check_in_time(self):
        for rec in self:
            user_tz = rec._context.get('tz') or rec.env.user.tz or 'Asia/Dhaka'
            local = pytz.timezone(user_tz)
            utc_offset = local.utcoffset(rec.check_in)
            c_time = (rec.check_in + utc_offset).time()
            rec.sudo().check_in_time = c_time.hour + c_time.minute / 60.0

    def sync(self):
        """
        Description:
        This function updates the attendance data by adding the attendance_id, check_in_time, and date for employees whose attendance_id or date is NULL. It also triggers the computation of attendance records for the updated attendance data.

        Parameters:

            self: an instance of the object

        Return Type: None

        Side Effects:

            Modifies the attendance_data table in the database
            Triggers the computation of attendance records in the misl.attendance table
            Logs messages to the logger

        Exceptions:

            Any exceptions that occur during execution will cause a rollback of the transaction in the database

        Example Usage:
            self.env['attendance.data'].sync()
        """
        attendance_query = """
                    WITH data AS (
                        SELECT
                            a.id as id,
                            EXTRACT(HOUR FROM a.check_in AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Dhaka') +
                            EXTRACT(MINUTE FROM a.check_in AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Dhaka') / 60.0 "check_in_time",
                            COALESCE(sh.date, shift.date, a.check_in::DATE) "date",
                            COALESCE(sh.id, shift.id) "attendance_id"
                        FROM
                        (SELECT id, employee_id, check_in FROM attendance_data WHERE date IS NULL OR attendance_id IS NULL) AS a

                        LEFT JOIN LATERAL
                        (SELECT id, date, (date + INTERVAL '1' DAY)::DATE AS check_out, employee_id, tz, COALESCE(expected_check_out2, expected_check_out) as c_out FROM misl_attendance WHERE is_night_shift = true) AS sh
                        ON a.check_in::DATE = sh.check_out AND a.employee_id = sh.employee_id AND a.check_in < (((sh.check_out + INTERVAL '1' HOUR * sh.c_out) AT TIME ZONE sh.tz) AT TIME ZONE 'UTC' + INTERVAL '3' HOUR)::TIMESTAMP

                        LEFT JOIN misl_attendance AS shift
                        ON a.check_in::DATE = shift.date AND a.employee_id = shift.employee_id

                        WHERE COALESCE(sh.id, shift.id) IS NOT NULL
                    )
                    UPDATE attendance_data attendance
                    SET date = data.date, attendance_id = data.attendance_id, check_in_time=data.check_in_time
                    FROM data
                    WHERE attendance.id = data.id

                    RETURNING data.attendance_id
                """
        ids = []
        try:
            _logger.info("Adding attendance_id to attendance data")
            self.env.cr.execute(attendance_query)
            ids = [row[0] for row in self.env.cr.fetchall() if row[0]]
            self.env.cr.commit()
            _logger.info(f"{len(ids)} attendance data updated")
        except Exception as e:
            self.env.cr.rollback()
            _logger.error("Rollback adding attendance_id to attendance data")
            _logger.exception(e)
        finally:
            self.env['misl.attendance'].sudo().with_context(avoid_recompute=True).compute_attendances(
                attendance_ids=ids)
            _logger.info("Done adding attendance_id to attendance raw data")

    def name_get(self):
        """Get default name"""
        res = [
            (
                rec.id,
                f"{rec.employee_id.name} - {str(rec.check_in)}",
            )
            for rec in self
        ]
        return res

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        res._compute_check_in_time()
        res.sync()
        return res
