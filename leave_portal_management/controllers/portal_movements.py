from odoo import http
from odoo.http import request
from datetime import datetime, timedelta
import base64
from odoo.exceptions import UserError, ValidationError
from odoo import fields, models


class PortalMovements(http.Controller):

    # movement apply
    @http.route(['/movements/apply'], type='http', auth='user', website=True, csrf=False)
    def apply_movements(self, **kwargs):
        movements_all = request.env['movement.movement'].sudo().search([])
        return request.render('leave_portal_management.portal_apply_movements', {
            'movements_all': movements_all
        })

    @http.route(['/movements/confirm/<int:movement_id>'], type='http', auth='user', website=True, csrf=False)
    def confirm_movement(self, movement_id, **kwargs):
        """Handle movement confirmation from portal"""
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.redirect('/my/movements?error=employee_not_found')

        # Get the movement record
        movement = request.env['movement.movement'].sudo().browse(movement_id)

        # Security check: ensure the movement belongs to the current user
        if not movement or movement.employee_id.user_id != user:
            return request.redirect('/my/movements?error=unauthorized')

        # Check if movement is in draft state
        if movement.state != 'draft':
            return request.redirect('/my/movements?error=not_draft')

        # Validate that movement has required fields
        if not movement.to_time:
            return request.redirect('/my/movements?error=missing_to_time')

        try:
            # Call the confirm method from the model
            movement.confirm()

            # Optional: Add success message (you'll need to handle this in template)
            return request.redirect('/my/movements?success=1')

        except ValidationError as e:
            # Handle validation errors
            return request.redirect(f'/my/movements?error={str(e)}')
        except Exception as e:
            # Handle other errors
            return request.redirect(f'/my/movements?error=unknown&message={str(e)}')

    @http.route(['/movements/cancel/<int:movement_id>'], type='http', auth='user', website=True, csrf=False)
    def cancel_movement(self, movement_id, **kwargs):
        """Handle movement cancellation from portal"""
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.redirect('/my/movements?error=employee_not_found')

        # Get the movement record
        movement = request.env['movement.movement'].sudo().browse(movement_id)

        # Security check: ensure the movement belongs to the current user
        if not movement or movement.employee_id.user_id != user:
            return request.redirect('/my/movements?error=unauthorized')

        # Check if movement can be cancelled (not in 'approved' state)
        if movement.state == 'approved':
            return request.redirect('/my/movements?error=cannot_cancel_approved')

        try:
            # Call the cancel method from the model
            # This will trigger action_mov_cancel() method
            movement.action_mov_cancel()

            # Alternative if you want direct state change:
            # movement.write({'state': 'cancel'})

            return request.redirect('/my/movements?success=cancelled')

        except ValidationError as e:
            # Handle validation errors from the model
            error_msg = str(e).replace(' ', '_').lower()
            return request.redirect(f'/my/movements?error={error_msg}')
        except Exception as e:
            # Handle other errors
            return request.redirect(f'/my/movements?error=cancel_failed&message={str(e)}')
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
                from_time = convert_to_odoo_datetime(from_time) - timedelta(hours=6)
            if to_time:
                to_time = convert_to_odoo_datetime(to_time) - timedelta(hours=6)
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

        # Process movements to format data
        processed_movements = []
        for move in movements:
            # Format date with +6 hours adjustment
            movement_date = ""
            if move.from_time:
                try:
                    # Add 6 hours to from_time
                    adjusted_time = move.from_time + timedelta(hours=6)
                    movement_date = adjusted_time.strftime('%Y-%m-%d %H:%M:%S')
                except Exception as e:
                    movement_date = str(move.from_time)

            # Calculate movement duration if both times exist
            movement_duration = ""
            if move.from_time and move.to_time:
                try:
                    # Calculate duration in hours
                    duration = (move.to_time - move.from_time).total_seconds() / 3600
                    movement_duration = f"{duration:.1f} hours"
                except:
                    movement_duration = move.movement_hours or ""
            else:
                movement_duration = move.movement_hours or ""

            # Get status display name
            status_display = {
                'draft': 'Draft',
                'confirm': 'Submitted',
                'validate': 'Approved',
                'refuse': 'Rejected',
                'cancel': 'Cancelled'
            }.get(move.state, move.state)

            # Status badge class
            status_class = {
                'draft': 'badge bg-secondary',
                'confirm': 'badge bg-warning',
                'validate': 'badge bg-success',
                'refuse': 'badge bg-danger',
                'cancel': 'badge bg-dark'
            }.get(move.state, 'badge bg-secondary')

            processed_movements.append({
                'id': move.id,
                'name': move.name or f"MOV/{move.id}",
                'employee_name': move.employee_id.display_name or "",
                'employee_email': move.employee_id.work_email or "",
                'type': move.type or "",
                'movement_date': movement_date,  # Already has +6 hours
                'movement_duration': movement_duration,
                'note': move.note or "",
                'state': move.state,
                'status_display': status_display,
                'status_class': status_class,
                'from_time_raw': move.from_time,  # Keep original for calculations if needed
                'to_time_raw': move.to_time,
            })

        return request.render('leave_portal_management.portal_my_movements', {
            'movements': processed_movements,  # Use processed data instead of raw
            'employee': employee
        })

    # hr_payslip: employee wise:
    @http.route(['/my/payslip'], type='http', auth='user', website=True, csrf=False)
    def get_payslip(self, **kwargs):
        # Get only payslips for the logged-in user
        user = request.env.user

        # Search for employee linked to this user
        employee = request.env['hr.employee'].sudo().search([
            ('user_id', '=', user.id)
        ], limit=1)

        if not employee:
            # No employee linked to this user
            return request.render('leave_portal_management.portal_my_payslips', {
                'payslip_all': [],
                'payslip_count': 0,
                'action_id': False,
                'error': 'no_employee'
            })

        # Get payslips only for this employee
        payslip_all = request.env['hr.payslip'].sudo().search([
            ('employee_id', '=', employee.id)
        ])

        action_id = request.env.ref('hr_payroll.act_hr_employee_payslip_list').id
        payslip_count = len(payslip_all)

        return request.render('leave_portal_management.portal_my_payslips', {
            'payslip_all': payslip_all,
            'payslip_count': payslip_count,
            'action_id': action_id,
            'employee': employee
        })

    @http.route(['/my/payslip/<int:payslip_id>'], type='http', auth='user', website=True, csrf=False)
    def get_payslip_details(self, payslip_id, **kwargs):
        payslip = request.env['hr.payslip'].sudo().browse(payslip_id)
        user = request.env.user

        # Check if payslip exists and belongs to the logged-in user
        if payslip and payslip.employee_id.user_id == user:
            return request.render('leave_portal_management.portal_payslip_detail', {
                'payslip': payslip
            })
        else:
            # Redirect with error message
            return request.redirect('/my/payslip?error=not_authorized')
