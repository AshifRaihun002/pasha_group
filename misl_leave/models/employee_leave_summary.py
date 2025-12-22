from odoo import models, fields, api, _
import datetime


class EmployeeLeaveSummary(models.Model):
    _name = "employee.leave.summary"
    _description = "Employee Leave Summary"

    leave_id = fields.Many2one('hr.leave', string="Leave")
    name = fields.Char(string="Name")
    holiday_status_id = fields.Many2one('hr.leave.type', string="Leave Type")
    allocated = fields.Integer(string="Allocated Leave")
    used = fields.Integer(string="Leave Taken")
    remaining = fields.Integer(string="Remaining Leave")
    employee_id = fields.Many2one('hr.employee', string="Employee")
    emp_id = fields.Char(string="Emp ID")

    def get_leave_summary(self, employee, allocation_date_from, allocation_date_to):
        date_from = allocation_date_from
        date_to = allocation_date_to
        if employee:
            employee_id = employee.id

            allocation_query = """
                select he.id as eid,
                    he.name as employee_name,
                    he.emp_id as emp_id,
                    sum(hla.number_of_days) as total_days,
                    hla.holiday_status_id,
                    hlt.id as holiday_status_id,
                    hlt.name as leave_type
                from hr_employee he
                left join hr_leave_allocation hla on hla.employee_id = he.id
                left join hr_leave_type hlt on hla.holiday_status_id = hlt.id
                where hla.state = 'validate'
                  and (hla.date_from <= '%s' and hla.date_to >= '%s')
                  and he.id = %s
                group by hla.holiday_status_id, hlt.id, hlt.name, hla.employee_id, he.name, he.id
            """ % (date_to, date_from, employee_id)
            self.env.cr.execute(allocation_query)
            row_lines = self.env.cr.dictfetchall()
            leave_type_obj = self.env['hr.leave.type'].search([('company_id', '=', employee.company_id.id)])
            employee_leave_data = {
                'name': employee.name,
                'emp_id': employee.emp_id,
                'leave': {leave_type.id: {'used': 0, 'remaining': 0, 'allocate': 0, 'name': leave_type.name} for
                          leave_type in leave_type_obj}
            }
            for line in row_lines:
                if employee_leave_data['leave'].get(line['holiday_status_id']):
                    employee_leave_data['leave'][line['holiday_status_id']]['allocate'] = line['total_days']
                    employee_leave_data['leave'][line['holiday_status_id']]['remaining'] = \
                    employee_leave_data['leave'][line['holiday_status_id']]['allocate'] - \
                    employee_leave_data['leave'][line['holiday_status_id']]['used']

            leave_query = """
                    select he.id as eid,
                        he.name as employee_name,
                        he.emp_id as emp_id,
                        sum(hl.number_of_days) as total_days,
                        hl.holiday_status_id as holiday_status_id,
                        hlt.name as leave_type
                        from hr_employee he
                        left join hr_leave hl on hl.employee_id = he.id
                        left join  hr_leave_type hlt on hl.holiday_status_id = hlt.id
                        where hl.request_date_from >= '%s' and hl.request_date_to <= '%s'and hl.state = 'validate' and he.id=%s
                        group by hl.holiday_status_id, hlt.name, hl.employee_id,he.name,he.id
            """ % (date_from, date_to, employee_id)

            self.env.cr.execute(leave_query)
            leave_row_lines = self.env.cr.dictfetchall()
            for row in leave_row_lines:
                if row['total_days'] and employee_leave_data['leave'].get(row['holiday_status_id']):
                    employee_leave_data['leave'][row['holiday_status_id']]['remaining'] = \
                    employee_leave_data['leave'][row['holiday_status_id']]['allocate'] - row['total_days']
                    employee_leave_data['leave'][row['holiday_status_id']]['used'] = row['total_days']

            return employee_leave_data
