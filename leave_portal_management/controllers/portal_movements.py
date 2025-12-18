from odoo import http
from odoo.http import request
from datetime import datetime
import base64

from odoo import fields, models


class PortalMovements(http.Controller):

    # movement apply
    @http.route(['/movements/apply'], type='http', auth='user', website=True, csrf=False)
    def apply_movements(self, **kwargs):
        movements_all = request.env['movement.movement'].sudo().search([])
        return request.render('leave_portal_management.portal_apply_movements', {
            'movements_all': movements_all
        })

    @http.route(['/movements/submit'], type='http', auth='user', website=True, csrf=False)
    def submit_movement(self, **kwargs):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.redirect('/my/movements')

        # Get form data
        movement_type = kwargs.get('movement_type')
        from_time = kwargs.get('from_time')
        to_time = kwargs.get('to_time')
        print('...from time:', from_time, '\n.........to_time:', to_time)
        description = kwargs.get('description')
        attachment = kwargs.get('attachment')

        # Validate required fields
        if not movement_type or not from_time or not to_time or not description:
            return request.render("leave_portal_management.portal_apply_movements", {
                'error': "All field's inputs are required!"
            })

        # Convert dates
        try:
            def convert_to_odoo_datetime(datetime_str):
                datetime_str = datetime_str.replace('T', ' ')
                if len(datetime_str) == 16:
                    datetime_str += ":00"

                datetime_obj = fields.Datetime.from_string(datetime_str)
                return datetime_obj

            if from_time:
                from_time = convert_to_odoo_datetime(from_time)
            if to_time:
                to_time = convert_to_odoo_datetime(to_time)
                print('........converted to_time:', to_time)

        except Exception as e:
            return request.render("leave_portal_management.portal_apply_movements", {
                'error': f"Invalid date/time format: {str(e)}"
            })

        print('........converted to_time:', to_time)

        # Handle file attachment (if any)
        attachment_id = False
        if attachment:
            attachment_id = request.env['ir.attachment'].sudo().create({
                'name': attachment.filename,
                'datas': base64.b64encode(attachment.read()),
                'res_model': 'movement.movement',
                'res_id': 0,
            })

        # Create movement request
        movement_request = request.env['movement.movement'].sudo().create({
            'employee_id': employee.id,
            'type': movement_type,
            'from_time': from_time,
            'to_time': to_time,
            'note': description,
            # 'attachment_id': attachment_id and attachment_id.id or False
        })

        # Redirect after submission
        return request.redirect('/my/movements')

    @http.route(['/my/movements'], type='http', auth='user', website=True)
    def my_movements(self, **kwargs):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.render('leave_portal_management.portal_my_movements', {'movements': []})

        # Get own and subordinate employees
        employee_ids = [employee.id]
        if employee.subordinate_ids:
            employee_ids += employee.subordinate_ids.ids

        # Show all relevant movements (own + subordinates)
        movements = request.env['movement.movement'].sudo().search([
            ('employee_id', 'in', employee_ids)
        ], order="create_date desc")

        return request.render('leave_portal_management.portal_my_movements', {
            'movements': movements
        })

    # hr_payslip: employee wise:
    @http.route(['/my/payslip'], type='http', auth='user', website=True, csrf=False)
    def get_payslip(self, **kwargs):
        # Get all payslips for the logged-in user
        payslip_all = request.env['hr.payslip'].sudo().search(['|',('employee_id.user_id', '=', request.env.user.id),('state', '=', 'verify')])
        action_id = request.env.ref('hr_payroll.act_hr_employee_payslip_list').id
        payslip_count = len(payslip_all)

        return request.render('leave_portal_management.portal_my_payslips', {
            'payslip_all': payslip_all,
            'payslip_count': payslip_count,
            'action_id': action_id
        })

    @http.route(['/my/payslip/<int:payslip_id>'], type='http', auth='user', website=True, csrf=False)
    def get_payslip_details(self, payslip_id, **kwargs):
        payslip = request.env['hr.payslip'].sudo().browse(payslip_id)

        if payslip and payslip.employee_id.user_id == request.env.user:
            return request.render('leave_portal_management.portal_payslip_detail', {
                'payslip': payslip
            })
        else:
            return request.redirect('/my/payslip')
