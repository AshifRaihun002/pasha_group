import json
from datetime import date, datetime, timedelta

from odoo import http
from odoo.http import Response, request


class DateTimeEncoder(json.JSONEncoder):
    def default(self, z):
        if isinstance(z, datetime):
            return str(z)
        elif isinstance(z, date):
            return str(z)
        else:
            return super().default(z)


class MislAttendance(http.Controller):
    @http.route(
        "/api/attendances/punch",
        type="json",
        auth="user",
        methods=["POST", "OPTIONS"],
        csrf=False,
    )
    def set_attendances(self, **args):
        """Set attendance for the logged in user"""
        try:
            usr = request.env.user
            data = {
                "employee_id": usr.employee_id.id,
                "check_in": args.get("check_in") or datetime.now(),
                "source": "app",
            }
            record = request.env["attendance.data"].sudo().create(data)

            return {"status": 200, "response": record.read()[0], "message": "Success"}

        except Exception as e:
            return {"status": 400, "response": e, "message": "Failed "}

    @http.route(
        ["/api/attendances/", "/api/attendances?days=<int:days>"],
        type="http",
        auth="user",
        methods=["GET", "OPTIONS"],
        csrf=False,
    )
    def get_attendances(self, days=31):
        days = int(days) - 1
        from_date = date.today() - timedelta(days=days)
        to_date = date.today()
        employee_id = request.env.user.employee_id

        domain = [
            ("employee_id", "=", employee_id.id),
            ("date", ">=", from_date),
            ("date", "<=", to_date),
        ]
        attendances = request.env["misl.attendance"].sudo().search(domain)

        headers = {"Content-Type": "application/json"}
        body = {"code": 200, "message": "OK", "response": attendances.read()}

        return Response(json.dumps(body, cls=DateTimeEncoder), headers=headers)

    @http.route(
        "/api/employees/me",
        type="http",
        auth="user",
        methods=["GET", "OPTIONS"],
        csrf=False,
    )
    def get_my_profile(self):
        """Get employee information for the logged in user"""

        headers = {"Content-Type": "application/json"}

        try:
            employee_id = request.env.user.employee_id
            data = {
                "id": employee_id.id,
                "name": employee_id.name,
                "job_title": employee_id.job_title,
                "emp_id": employee_id.emp_id,
                "first_contract_date": employee_id.first_contract_date,
                "company": {
                    "id": employee_id.company_id.id,
                    "name": employee_id.company_id.name,
                },
                "operating_unit": {
                    "id": employee_id.operating_unit_id.id,
                    "name": employee_id.operating_unit_id.name,
                },
                "department": {
                    "id": employee_id.department_id.id,
                    "name": employee_id.department_id.name,
                },
                "work_phone": employee_id.work_phone,
                "work_email": employee_id.work_email,
                "mobile_number": employee_id.mobile_phone,
                "device_id": employee_id.device_id,
                "job_status": employee_id.job_status,
                "language": employee_id.lang,
                "latitude": employee_id.address_id.partner_latitude,
                "longitude": employee_id.address_id.partner_longitude,
            }
            body = {"code": 200, "message": "OK", "response": data}

            return Response(json.dumps(body, cls=DateTimeEncoder), headers=headers)

        except Exception as e:
            body = {"code": 400, "message": "Failed", "response": str(e)}

            return Response(json.dumps(body, cls=DateTimeEncoder), headers=headers)
