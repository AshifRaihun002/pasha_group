from odoo import models

class EmployeeLeaveSummary(models.AbstractModel):
    _name = 'employee.leave.summary'
    _description = 'Leave Summary Helper'

    def get_leave_summary(self, employee, allocation_date_from, allocation_date_to):
        summary = {}

        # Fetch all leave types
        leave_types = self.env['hr.leave.type'].sudo().search([])

        for leave_type in leave_types:
            # Fetch allocated leaves
            allocated_leaves = self.env['hr.leave.allocation'].sudo().search([
                ('employee_id', '=', employee.id),
                ('holiday_status_id', '=', leave_type.id),
                ('state', '=', 'validate'),
                ('create_date', '>=', allocation_date_from),
                ('create_date', '<=', allocation_date_to)
            ])
            allocated = sum(allocated_leaves.mapped('number_of_days'))

            # Fetch taken leaves
            taken_leaves = self.env['hr.leave'].sudo().search([
                ('employee_id', '=', employee.id),
                ('holiday_status_id', '=', leave_type.id),
                ('state', '=', 'validate'),
                ('request_date_from', '>=', allocation_date_from),
                ('request_date_to', '<=', allocation_date_to)
            ])
            taken = sum(taken_leaves.mapped('number_of_days'))

            # Build summary
            summary[leave_type.name] = {
                'allocated': allocated,
                'taken': taken,
                'remaining': allocated - taken
            }

        return summary