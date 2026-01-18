from odoo import http
from odoo.http import request
from datetime import datetime, date
import base64


class PortalLeave(http.Controller):
    class PortalLeave(http.Controller):

        @http.route(['/my/leaves', '/my/leave'], type='http', auth='user', website=True)
        def my_leaves(self, **kwargs):
            user = request.env.user

            # Get employee
            employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)
            if not employee:
                return request.render('leave_portal_management.portal_my_leaves', {
                    'leaves': [],
                    'processed_leaves': [],
                    'leave_summary': [],
                })

            # Get allocated leave types from hr.leave.allocation
            allocated_leaves = request.env['hr.leave.allocation'].sudo().search([
                ('employee_id', '=', employee.id),
                ('state', '=', 'validate'),  # Only approved allocations
                ('holiday_status_id.active', '=', True),  # Only active leave types
            ])

            allocated_leave_types = []
            for allocation in allocated_leaves:
                leave_type = allocation.holiday_status_id
                if leave_type.id not in [lt['id'] for lt in allocated_leave_types]:
                    allocated_leave_types.append({
                        'id': leave_type.id,
                        'name': leave_type.name,
                    })
            # Get distinct allocated leave type IDs
            allocated_leave_type_ids = allocated_leaves.mapped('holiday_status_id.id')

            # Filter leaves based on allocated leave types
            leaves = request.env['hr.leave'].sudo().search([
                ('employee_id.user_id', '=', user.id),
                ('holiday_status_id', 'in', allocated_leave_type_ids)  # Filter by allocated types
            ])

            # Process leaves to format dates and status labels
            processed_leaves = []
            for leave in leaves:
                # Format start date
                start_date = ''
                if leave.request_date_from:
                    if isinstance(leave.request_date_from, (datetime, date)):
                        start_date = leave.request_date_from.strftime('%Y-%m-%d')
                    else:
                        start_date = str(leave.request_date_from)
                elif leave.date_from:
                    if isinstance(leave.date_from, (datetime, date)):
                        start_date = leave.date_from.strftime('%Y-%m-%d')
                    else:
                        start_date = str(leave.date_from)

                # Format end date
                end_date = ''
                if leave.request_date_to:
                    if isinstance(leave.request_date_to, (datetime, date)):
                        end_date = leave.request_date_to.strftime('%Y-%m-%d')
                    else:
                        end_date = str(leave.request_date_to)
                elif leave.date_to:
                    if isinstance(leave.date_to, (datetime, date)):
                        end_date = leave.date_to.strftime('%Y-%m-%d')
                    else:
                        end_date = str(leave.date_to)

                # Get total days from the model field
                total_days = leave.number_of_days or 0
                leave_type = leave.holiday_status_id.name or ""

                # Status labels
                status_labels = {
                    'draft': 'Draft',
                    'confirm': 'Submitted',
                    'validate1': 'Supervisor Approved',
                    'validate2': 'Head Approved',
                    'validate': 'HR Approved',
                    'refuse': 'Rejected',
                    'cancel': 'Cancelled',
                    'approved': 'Approved'
                }

                status_display = status_labels.get(leave.state, leave.state)

                processed_leaves.append({
                    'id': leave.id,
                    'leave_type': leave_type,
                    'start_date': start_date,
                    'end_date': end_date,
                    'total_days': total_days,
                    'status': leave.state,
                    'status_display': status_display,
                    'badge_class': {
                        'draft': 'badge bg-secondary',
                        'confirm': 'badge bg-warning',
                        'validate1': 'badge bg-info',
                        'validate2': 'badge bg-primary',
                        'validate': 'badge bg-success',
                        'refuse': 'badge bg-danger',
                        'cancel': 'badge bg-dark',
                    }.get(leave.state, 'badge bg-secondary')
                })

            # Get allocated leave types for display (if needed for UI)
            allocated_leave_types = []
            for allocation in allocated_leaves:
                leave_type = allocation.holiday_status_id
                allocated_leave_types.append({
                    'id': leave_type.id,
                    'name': leave_type.name,
                    'allocation_id': allocation.id,
                    'number_of_days': allocation.number_of_days,
                    'remaining_days': allocation.number_of_days_display,
                })

            # Date range: entire year
            current_year = datetime.today().year
            allocation_date_from = f"{current_year}-01-01"
            allocation_date_to = f"{current_year}-12-31"

            leave_summary_data = request.env['employee.leave.summary'].sudo().get_leave_summary(
                employee=employee,
                allocation_date_from=allocation_date_from,
                allocation_date_to=allocation_date_to
            )

            filtered_leave_summary = []

            for allocation in allocated_leaves:
                leave_type = allocation.holiday_status_id

                # Calculate used days for this leave type in current year
                used_leaves = request.env['hr.leave'].sudo().search([
                    ('employee_id', '=', employee.id),
                    ('holiday_status_id', '=', leave_type.id),
                    ('state', 'in', ['confirm', 'validate1', 'validate2', 'validate']),
                    ('request_date_from', '>=', allocation_date_from),
                    ('request_date_to', '<=', allocation_date_to)
                ])

                total_used = sum(leave.number_of_days for leave in used_leaves)
                allocated_days = allocation.number_of_days
                remaining_days = allocated_days - total_used

                filtered_leave_summary.append({
                    'name': leave_type.name,
                    'allocate': allocated_days,
                    'used': total_used,
                    'remaining': max(remaining_days, 0)  # Ensure non-negative
                })

            # # If get_leave_summary doesn't return leave_type_id, filter by name
            # if not filtered_leave_summary and leave_summary_data:
            #     allocated_leave_type_names = [lt['name'] for lt in allocated_leave_types]
            #     for summary in leave_summary_data:
            #         if summary.get('name') in allocated_leave_type_names:
            #             filtered_leave_summary.append(summary)

            return request.render('leave_portal_management.portal_my_leaves', {
                'leaves': leaves,
                'processed_leaves': processed_leaves,
                'allocated_leave_types': allocated_leave_types,  # Pass allocated leave types to template
                 'leave_summary': filtered_leave_summary,
            })

    @http.route(['/leave/cancel/<int:leave_id>'], type='http', auth='user', website=True, csrf=False)
    def cancel_leave(self, leave_id, **kwargs):
        """Handle leave cancellation from portal"""
        user = request.env.user

        # Get the leave record
        leave = request.env['hr.leave'].sudo().browse(leave_id)

        # Check if leave exists and belongs to the current user
        if not leave.exists() or leave.employee_id.user_id != user:
            return request.redirect('/my/leaves?error=not_found')

        # Check if leave can be cancelled
        if leave.state in ['cancel', 'validate']:
            return request.redirect('/my/leaves?error=cannot_cancel')

        try:
            # Cancel the leave
            leave.action_cancel()
            # Redirect with success message
            return request.redirect('/my/leaves?success=cancelled')
        except Exception as e:
            # Redirect with error message
            return request.redirect(f'/my/leaves?error={str(e)}')

    @http.route(['/leave/apply', '/leave/apply/<int:leave_id>'], type='http', auth='user', website=True)
    def apply_leave(self, leave_id=None, **kwargs):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.redirect('/my/leaves')

        # Get allocated leave types from hr.leave.allocation
        allocated_leaves = request.env['hr.leave.allocation'].sudo().search([
            ('employee_id', '=', employee.id),
            ('state', '=', 'validate'),  # Only approved allocations
            ('holiday_status_id.active', '=', True),  # Only active leave types
        ])

        # Get distinct allocated leave types
        allocated_leave_types = []
        seen_types = set()

        for allocation in allocated_leaves:
            leave_type = allocation.holiday_status_id
            if leave_type.id not in seen_types:
                # Check if there are remaining days (optional)
                remaining_days = allocation.number_of_days - allocation.leaves_taken
                if remaining_days > 0:  # Only show if there are days left
                    allocated_leave_types.append(leave_type)
                    seen_types.add(leave_type.id)

        # If editing existing leave
        leave = None
        if leave_id:
            leave = request.env['hr.leave'].sudo().browse(leave_id)
            if leave.employee_id.user_id != user:
                return request.redirect('/my/leaves')

        # Prepare default values
        values = {
            'allocated_leave_types': allocated_leave_types,
            'holiday_status_id': leave.holiday_status_id.id if leave else '',
            'date_from': leave.request_date_from or leave.date_from if leave else '',
            'date_to': leave.request_date_to or leave.date_to if leave else '',
            'total_days': leave.number_of_days if leave else 0,
            'description': leave.description if leave else '',
        }

        return request.render('leave_portal_management.portal_apply_leave', values)

    @http.route(['/leave/submit'], type='http', auth='user', methods=['POST'], website=True, csrf=False)
    def submit_leave(self, **post):
        """Handle leave application submission"""
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', request.env.user.id)], limit=1)
        if not employee:
            return request.redirect('/my/leaves')

        # Convert string dates to actual datetime
        try:
            date_from = datetime.strptime(post.get('date_from'), '%Y-%m-%d')
            date_to = datetime.strptime(post.get('date_to'), '%Y-%m-%d')
            total_days = (date_to - date_from).days + 1
            print('Dates:', date_from, date_to, 'Total days:', total_days)
            if date_to < date_from:
                return request.render("leave_portal_management.portal_apply_leave", {
                    'error': "End date cannot be before start date!"
                })

                # Optional: Check if total days is at least 1
            if total_days <= 0:
                return request.render("leave_portal_management.portal_apply_leave", {
                    'error': "Invalid date range!"
                })
        except ValueError:
            return request.render("leave_portal_management.portal_apply_leave", {
                'error': "Invalid date format!"
            })

        # Get description field
        description = post.get('description', '')

        # Leave request values
        leave_values = {
            'employee_id': employee.id,
            'holiday_status_id': int(post.get('leave_type')),
            'request_date_from': date_from,
            'request_date_to': date_to,
            'state': 'confirm',
            'name': description,
        }

        leave_request = request.env['hr.leave'].sudo().create(leave_values)

        # Handle file attachment (if provided)
        file = request.httprequest.files.get('attachment')  # ✅ Corrected this line
        if file:
            attachment_values = {
                'name': file.filename,
                'res_model': 'hr.leave',
                'res_id': leave_request.id,
                'type': 'binary',
                'datas': base64.b64encode(file.read()).decode('utf-8'),
                'mimetype': file.content_type,
            }
            request.env['ir.attachment'].sudo().create(attachment_values)

        # Send email notification if the leave was created
        if leave_request:
            try:
                approval_template = request.env.ref("misl_leave.leave_approval_email_template").sudo()
                if approval_template:
                    approval_template.send_mail(leave_request.id, force_send=True)
            except Exception as e:
                # Log or silently handle the failure if template not found or other issue
                request.env['ir.logging'].sudo().create({
                    'name': 'Leave Submission',
                    'type': 'server',
                    'level': 'warning',
                    'message': f'Failed to send email: {str(e)}',
                    'path': 'leave_portal',
                    'func': 'submit_leave',
                    'line': 0,
                })

            # Redirect back to leave list after submission
        return request.redirect('/my/leaves')
