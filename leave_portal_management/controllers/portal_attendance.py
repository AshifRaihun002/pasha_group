from odoo import http, fields
from odoo.http import request
from datetime import datetime
import base64


class PortalAttendance(http.Controller):

    @http.route(['/my/attendance'], type='http', auth='user', website=True)
    def my_attendances(self, **post):
        user = request.env.user
        default_today_date = fields.date.today()

        date_from = post.get('date_from')
        date_to = post.get('date_to')

        try:
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date() if date_from else default_today_date
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date() if date_to else default_today_date
        except ValueError:
            date_from, date_to = default_today_date, default_today_date

        attendances = request.env['misl.attendance'].sudo().search([('employee_id.user_id', '=', user.id), ('date', '>=', date_from), ('date', '<=', date_to)])

        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)])

        if not employee:
            return request.render('leave_portal_management.portal_my_attendances',
                                  {'attendances': [], 'attendances_summary': {}})

        current_year = datetime.today().year


        attendance_summary_model = request.env['misl.attendance'].sudo()
        attendance_summary = attendance_summary_model._compute_attendance()


        return request.render('leave_portal_management.portal_my_attendances', {
            'attendances': attendances,
            'attendance_summary': attendance_summary
        })

    @http.route(['/filter_attendance/apply'], type='http', auth='user', website=True, csrf=False)
    def apply_attendance_filter(self, **kwargs):
        return request.render('leave_portal_management.portal_fetch_attendance')

    @http.route(['/my/fetched_attendance'], type='http', auth='user', methods=['POST'], website=True, csrf=False)
    def fetch_attendance(self, **post):
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', request.env.user.id)], limit=1)
        if not employee:
            return request.redirect('/my/attendance')

        # Get dates from POST request
        date_from = post.get('date_from')
        date_to = post.get('date_to')

        try:
            date_from = datetime.strptime(date_from, '%Y-%m-%d') if date_from else fields.Date.today()
            date_to = datetime.strptime(date_to, '%Y-%m-%d') if date_to else fields.Date.today()

            if date_to < date_from:
                return request.render("leave_portal_management.portal_fetch_attendance", {
                    'error': "End date cannot be before start date!"
                })
        except ValueError:
            return request.render("leave_portal_management.portal_fetch_attendance", {
                'error': "Invalid date format!"
            })

        # Get description field
        description = post.get('description', '')

        # Redirect to attendance page with query params
        return request.redirect(f'/my/attendance?date_from={date_from.date()}&date_to={date_to.date()}')