from odoo import http, fields
from odoo.http import request
from datetime import datetime
import base64


class PortalEmployee(http.Controller):

    @http.route(['/my/profile', '/my/employee'], type='http', auth='user', website=True)
    def my_employee_profile(self, **kwargs):
        """Display employee profile details"""
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.render('leave_portal_management.portal_no_employee', {
                'error': "No employee record found for your user account."
            })

        # Get employee contract details
        contract = employee.contract_id if employee.contract_id else False

        # Get supervisor information
        supervisor = employee.parent_id if employee.parent_id else False

        # Get department information
        department = employee.department_id if employee.department_id else False

        # Get job information
        job = employee.job_id if employee.job_id else False

        return request.render('leave_portal_management.portal_my_employee', {
            'employee': employee,
            'contract': contract,
            'supervisor': supervisor,
            'department': department,
            'job': job,
        })

    @http.route(['/my/profile/edit'], type='http', auth='user', website=True, csrf=False)
    def edit_employee_profile(self, **kwargs):
        """Render the employee profile edit form"""
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.redirect('/my/profile')

        # Get available blood groups
        blood_groups = request.env['misl.bloodgroup'].sudo().search([])

        # Get available districts (states)
        districts = request.env['res.country.state'].sudo().search([('country_id.code', '=', 'BD')])

        return request.render('employee_portal.portal_edit_employee', {
            'employee': employee,
            'blood_groups': blood_groups,
            'districts': districts,
        })

    @http.route(['/my/profile/update'], type='http', auth='user', methods=['POST'], website=True, csrf=False)
    def update_employee_profile(self, **post):
        """Handle employee profile update"""
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)], limit=1)

        if not employee:
            return request.redirect('/my/profile')

        try:
            # Prepare update values
            update_values = {
                'personal_mobile': post.get('personal_mobile'),
                'private_email': post.get('private_email'),
                'emergency_contact': post.get('emergency_contact'),
                'emergency_realtionship': post.get('emergency_relationship'),
                'emergency_address': post.get('emergency_address'),
                'permanent_address': post.get('permanent_address'),
                'height': post.get('height'),
                'identify_symbol': post.get('identify_symbol'),
                'religion': post.get('religion'),
                'tin': post.get('tin'),
            }

            # Handle Many2one fields
            if post.get('group'):
                update_values['group'] = int(post.get('group'))

            if post.get('state_id'):
                update_values['state_id'] = int(post.get('state_id'))

            # Update employee record
            employee.write(update_values)

            # Process education records
            self._update_education_records(employee, post)

            # Process work experience records
            self._update_experience_records(employee, post)

            # Process nominee records
            self._update_nominee_records(employee, post)

            return request.redirect('/my/profile')

        except Exception as e:
            # Get data again for re-rendering form
            blood_groups = request.env['misl.bloodgroup'].sudo().search([])
            districts = request.env['res.country.state'].sudo().search([('country_id.code', '=', 'BD')])

            return request.render('employee_portal.portal_edit_employee', {
                'employee': employee,
                'blood_groups': blood_groups,
                'districts': districts,
                'error': str(e),
            })

    def _update_education_records(self, employee, post):
        """Update education records"""
        # This is a simplified version - you'll need to implement based on your form structure
        pass

    def _update_experience_records(self, employee, post):
        """Update work experience records"""
        # This is a simplified version - you'll need to implement based on your form structure
        pass

    def _update_nominee_records(self, employee, post):
        """Update nominee records"""
        # This is a simplified version - you'll need to implement based on your form structure
        pass