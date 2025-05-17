import logging
import os
import sys
from datetime import datetime, timedelta

import pytz
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from zk import ZK


sys.path.insert(1, os.path.abspath("./pyzk"))
_logger = logging.getLogger(__name__)


def tz_get():
    return [(x, x) for x in pytz.all_timezones]


class DeviceConfig(models.Model):
    _name = "device.config"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Device Configuration"
    _rec_name = "id"
    _order = "id desc"

    _sql_constraints = [
        (
            "device_ip_unique",
            "unique(device_ip)",
            "Device IP already assigned. Please use another IP!",
        ),
        (
            "location_unique",
            "unique(location)",
            "Device Location already assigned.  Please use another device location!",
        ),
    ]

    device_ip = fields.Char(string="Device IP", required=True)
    device_port = fields.Integer(string="Port No", required=True, default="4370")
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.user.company_id.id,
    )
    location = fields.Char(string="Location", required=True)
    password = fields.Integer(string="Password", default="0")
    last_online = fields.Datetime(string="Last Checked")
    last_execution_date = fields.Datetime(string="Last Synced")
    prev_day = fields.Integer(string="Sync Previous Day", default=7, required=True)
    device_status = fields.Selection(
        [
            ("online", "Online"),
            ("offline", "Offline"),
        ],
        tracking=True,
    )

    tz = fields.Selection(
        tz_get(), store=True, string="Timezone", required=True, default="Asia/Dhaka"
    )
    cron_id = fields.Many2one(
        string="Cron ID", comodel_name="ir.cron", ondelete="cascade", default=None
    )

    @api.constrains('prev_day')
    def _prev_day_validation(self):
        for rec in self:
            if rec.prev_day < 1:
                raise ValidationError(_("Invalid Fields: Sync Previous Day!\nPlease use positive integer except 0."))


    def name_get(self):
        res = [
            (record.id, f"{record.location} - Device ID: {record.id}")

            for record in self
        ]

        return res

    @api.model_create_multi
    def create(self, vals_list):
        record = super(DeviceConfig, self).create(vals_list)

        if record:
            vals = {
                "user_id": 1,
                "interval_number": 12,
                "interval_type": "hours",
                "active": True,
                "nextcall": (datetime.now() + timedelta(minutes=1)),
                # "numbercall": -1,
                "priority": 5,
                "state": "code",
                "type": "ir.actions.server",
                "code": f"model.pull_from_device(device_id={record.id})",
                "activity_date_deadline_range_type": "days",
                "activity_user_type": "specific",
                "activity_user_field_name": "user_id",
                "binding_model_id": False,
                "binding_type": "action",
                "name": f"Pull From Device {record.id}, Location: {record.location}",
                # "doall": False,
                "model_id": int(
                    self.env["ir.model"].search([("model", "=", "device.config")]).id
                ),
                "crud_model_id": False,
                "link_field_id": False,
                "template_id": False,
                "activity_type_id": False,
                "activity_summary": False,
                "activity_date_deadline_range": 0,
                "activity_user_id": False,
                "activity_note": "<p><br></p>",
                "usage": "ir_cron",
            }

            CronObj = self.env["ir.cron"].sudo().create(vals)

            if CronObj:
                record.cron_id = CronObj.id

            return record

    def write(self, vals):
        res = super().write(vals)

        return res

    def unlink(self):
        cron_id = self.cron_id
        res = super().unlink()

        if cron_id:
            try:
                self.env["ir.cron"].sudo().search([("id", "=", cron_id.id)]).unlink()
            except Exception as e:
                raise ValidationError(f"Cron id Does not exist. Error: {e}")
        else:
            _logger.info("Cron id Does not exist")

        return res

    def pull_from_device(self, device_id=None):
        device = self.browse(device_id or self.id)
        try:
            zk = ZK(
                device.device_ip, port=int(device.device_port), password=device.password, timeout=60, force_udp=False,
                ommit_ping=True
            )
            conn = zk.connect()
            _logger.info(
                f"Device {device.id} connected with IP:Port {device.device_ip}:{device.device_port}"
            )
            _logger.info(f"Getting Attendances from device {device.id}")
            attendances = conn.get_attendance()

            # if not device.last_execution_date:
            #     device.last_execution_date = "2020-01-01 00:00:00"
            start_at = fields.Datetime.now() - timedelta(days=device.prev_day or 1)

            vals = ",".join(
                """({x.user_id}, '{x.timestamp}'::TIMESTAMP AT TIME ZONE '{tz}' AT TIME ZONE 'UTC')""".format(
                    x=x, tz=device.tz
                )

                for x in attendances

                if x.timestamp >= start_at
            )
            conn.disconnect()
            _logger.info(
                f"Device {device.id} disconnected with IP:Port {device.device_ip}:{device.device_port}"
            )

            user_tz = (
                device.tz or self._context.get("tz") or self.env.user.tz or "Asia/Dhaka"
            )
            local = pytz.timezone(user_tz)
            utc_offset = local.utcoffset(datetime.now()).seconds / 3600.0

            q = """
                SELECT
                    E.id "employee_id",
                    dd.check_in "check_in",
                    EXTRACT(hour FROM dd.check_in) + {utc_offset} + (EXTRACT(minute FROM dd.check_in) + ROUND(EXTRACT(SECOND FROM dd.check_in) / 60.0))/60.0 AS check_in_time,
                    COALESCE(sh.date, shift.date, dd.check_in::DATE) "date",
                    COALESCE(sh.id, shift.id) "attendance_id",
                    {device_id} "device_id",
                    'device' "source"
                FROM device_data dd

                LEFT JOIN hr_employee E
                ON dd.device_id = E.device_id

                LEFT JOIN LATERAL
                (SELECT id, date, (date + INTERVAL '1' DAY)::DATE AS check_out, employee_id, tz, COALESCE(expected_check_out2, expected_check_out) as c_out FROM misl_attendance WHERE is_night_shift = true) AS sh
                ON dd.check_in::DATE = sh.check_out AND E.id = sh.employee_id AND dd.check_in < (((sh.check_out + INTERVAL '1' HOUR * sh.c_out) AT TIME ZONE sh.tz) AT TIME ZONE 'UTC' + INTERVAL '3' HOUR)::TIMESTAMP

                LEFT JOIN misl_attendance AS shift
                ON dd.check_in::DATE = shift.date and E.id = shift.employee_id

                WHERE E.id IS NOT NULL
            """.format(
                device_id=device.id, utc_offset=utc_offset
            )

            query = """
                CREATE TEMP TABLE device_data (device_id VARCHAR, check_in TIMESTAMP);
                INSERT INTO device_data (device_id, check_in)
                VALUES
                {vals};

                INSERT INTO attendance_data (employee_id, check_in, check_in_time, date, attendance_id, device_id, source)
                {q}
                ON CONFLICT (employee_id, check_in) DO NOTHING

                RETURNING attendance_id
            """.format(
                vals=vals, q=q
            )
            print(vals)
            if vals:
                ids = []
                try:
                    _logger.info("Creating attendance data")
                    self.env.cr.execute(query)

                    ids = [row[0] for row in self.env.cr.fetchall() if row[0]]
                    self.env.cr.commit()
                    print(f"Testing*** {ids}")
                    _logger.info(f"{len(ids)} attendance data created")
                    device.last_execution_date = datetime.now()
                except Exception as e:
                    self.env.cr.rollback()
                    _logger.error("Rollback creating attendance data")
                    _logger.exception(e)
                finally:
                    self.env.cr.flush()
                    self.env["misl.attendance"].sudo().compute_attendances(
                        attendance_ids=ids
                    )
            else:
                _logger.info("New attendance data not found")

        except Exception as e:
            _logger.info("----Exception-------")
            _logger.warning(f"Process terminated for device {device.id}")
            _logger.exception(e)
        finally:
            _logger.info(f"Done attendance data sync for device id {device.id}")
