from odoo import models, api
from collections import defaultdict
from datetime import datetime
from dateutil.relativedelta import relativedelta


class HrLeave(models.Model):
    _inherit = 'hr.leave'

    @api.model
    def get_dashboard_kpi(self, domain):
        """Get KPI data for leave dashboard cards"""

        # Base domain
        base_domain = domain if domain else []

        # Count by state
        draft_count = self.search_count(base_domain + [('state', '=', 'draft')])
        confirm_count = self.search_count(base_domain + [('state', '=', 'confirm')])
        validate_count = self.search_count(base_domain + [('state', '=', 'validate')])
        refuse_count = self.search_count(base_domain + [('state', '=', 'refuse')])

        # Total leave days requested
        all_leaves = self.search(base_domain)
        total_days = sum(leave.number_of_days for leave in all_leaves)

        # Pending approvals (confirm state)
        pending_approval = confirm_count

        # Average leave duration
        avg_duration = total_days / len(all_leaves) if all_leaves else 0

        return {
            'draft': draft_count,
            'confirm': confirm_count,
            'validated': validate_count,
            'refused': refuse_count,
            'total_days': total_days,
            'pending_approval': pending_approval,
            'avg_duration': round(avg_duration, 2)
        }

    @api.model
    def get_dashboard_charts(self, domain):
        """Get chart data for leave dashboard"""

        base_domain = domain if domain else []
        leaves = self.search(base_domain)

        # 1. Leaves by State (Pie Chart)
        state_data = defaultdict(int)
        state_labels = {
            'draft': 'Draft',
            'confirm': 'To Approve',
            'refuse': 'Refused',
            'validate': 'Approved',
            'validate1': 'Second Approval'
        }

        for leave in leaves:
            state_data[state_labels.get(leave.state, leave.state)] += 1

        leaves_by_state = {
            'labels': list(state_data.keys()),
            'values': list(state_data.values())
        }

        # 2. Leaves by Type (Doughnut Chart)
        type_data = defaultdict(int)

        for leave in leaves:
            if leave.holiday_status_id:
                type_data[leave.holiday_status_id.name] += 1

        leaves_by_type = {
            'labels': list(type_data.keys()),
            'values': list(type_data.values())
        }

        # 3. Leaves by Month (Line Chart)
        month_data = defaultdict(int)

        for leave in leaves:
            if leave.request_date_from:
                month_key = leave.request_date_from.strftime('%Y-%m')
                month_label = leave.request_date_from.strftime('%b %Y')
                month_data[month_label] = month_data.get(month_label, 0) + 1

        # Sort by date
        sorted_months = sorted(month_data.items(),
                               key=lambda x: datetime.strptime(x[0], '%b %Y'))

        leaves_by_month = {
            'labels': [month for month, _ in sorted_months],
            'values': [count for _, count in sorted_months]
        }

        # 4. Leave Days by Type (Bar Chart)
        days_by_type = defaultdict(float)

        for leave in leaves:
            if leave.holiday_status_id:
                days_by_type[leave.holiday_status_id.name] += leave.number_of_days

        leave_days_by_type = {
            'labels': list(days_by_type.keys()),
            'values': list(days_by_type.values())
        }

        # 5. Top Employees by Leave Days (Horizontal Bar)
        employee_data = defaultdict(lambda: {'name': '', 'days': 0})

        for leave in leaves:
            if leave.employee_id:
                emp_id = leave.employee_id.id
                employee_data[emp_id]['name'] = leave.employee_id.name
                employee_data[emp_id]['days'] += leave.number_of_days

        # Sort by days and get top 10
        sorted_employees = sorted(
            employee_data.items(),
            key=lambda x: x[1]['days'],
            reverse=True
        )[:10]

        top_employees = {
            'labels': [emp_info['name'] for _, emp_info in sorted_employees],
            'values': [emp_info['days'] for _, emp_info in sorted_employees]
        }

        # 6. Leave Duration Distribution (Bar Chart)
        duration_ranges = {
            '1 Day': 0,
            '2-3 Days': 0,
            '4-7 Days': 0,
            '8-14 Days': 0,
            '15+ Days': 0
        }

        for leave in leaves:
            days = leave.number_of_days
            if days <= 1:
                duration_ranges['1 Day'] += 1
            elif days <= 3:
                duration_ranges['2-3 Days'] += 1
            elif days <= 7:
                duration_ranges['4-7 Days'] += 1
            elif days <= 14:
                duration_ranges['8-14 Days'] += 1
            else:
                duration_ranges['15+ Days'] += 1

        duration_distribution = {
            'labels': list(duration_ranges.keys()),
            'values': list(duration_ranges.values())
        }

        # 7. Department-wise Leave Count
        dept_data = defaultdict(int)

        for leave in leaves:
            if leave.employee_id and leave.employee_id.department_id:
                dept_data[leave.employee_id.department_id.name] += 1
            else:
                dept_data['No Department'] += 1

        leaves_by_department = {
            'labels': list(dept_data.keys()),
            'values': list(dept_data.values())
        }

        return {
            'leaves_by_state': leaves_by_state,
            'leaves_by_type': leaves_by_type,
            'leaves_by_month': leaves_by_month,
            'leave_days_by_type': leave_days_by_type,
            'top_employees': top_employees,
            'duration_distribution': duration_distribution,
            'leaves_by_department': leaves_by_department
        }