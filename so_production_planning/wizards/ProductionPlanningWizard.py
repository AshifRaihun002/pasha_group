from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta
import calendar


class ProductionPlanningWizard(models.TransientModel):
    _name = 'production.planning.wizard'
    _description = 'Production Planning Wizard'

    planning_id = fields.Many2one(
        'so.production.planning',
        string='Production Planning',
        default=lambda self: self.env.context.get('active_id'),
        required=True
    )
    planning_period = fields.Selection([
        ('monthly', 'Monthly'),
        ('weekly', 'Weekly'),
        ('daily', 'Daily')],
        string='Planning Period',
        default='monthly',
        required=True
    )
    exclude_fridays = fields.Boolean(
        string='Exclude Fridays',
        default=True,
        help="Exclude Fridays from daily and weekly planning"
    )

    @api.constrains('planning_id')
    def _check_dates(self):
        for wizard in self:
            if wizard.planning_id.plan_start_date > wizard.planning_id.plan_end_date:
                raise ValidationError(_("Plan end date cannot be before start date."))

    def action_generate_planning(self):
        self.ensure_one()
        planning = self.planning_id

        # Validate dates
        if planning.plan_start_date > planning.plan_end_date:
            raise UserError(_("Plan end date cannot be before start date."))

        # Clear existing planning lines for these products
        planning.planning_line_ids.filtered(
            lambda l: l.product_id in planning.planned_product_ids.mapped('product_id')
        ).unlink()

        # Get periods based on selected planning period
        if self.planning_period == 'monthly':
            periods = self._get_month_ranges(planning.plan_start_date, planning.plan_end_date)
        elif self.planning_period == 'weekly':
            periods = self._get_week_ranges_respecting_months(planning.plan_start_date, planning.plan_end_date)
        else:  # daily
            periods = self._get_daily_ranges(planning.plan_start_date, planning.plan_end_date)

        period_count = len(periods)
        if period_count == 0:
            raise UserError(_("No valid periods found for planning."))

        for product_line in planning.planned_product_ids:
            total_qty = product_line.quantity
            if total_qty <= 0:
                continue

            # Convert to integer for planning
            total_qty = int(round(total_qty))

            # Calculate base quantity per period and remainder
            base_qty = total_qty // period_count
            remainder = total_qty % period_count

            quantities = [base_qty] * period_count
            for i in range(int(remainder)):  # Ensure remainder is integer
                quantities[i] += 1
            shift_template = self.env['planning.slot.template'].search([], order='id', limit=1)
            first_shift = shift_template.id if shift_template else ''
            # Create planning lines
            for i, period in enumerate(periods):
                self.env['so.production.planning.line'].create({
                    'planning_id': planning.id,
                    'product_id': product_line.product_id.id,
                    'target_quantity': quantities[i],
                    'initial_quantity': quantities[i],
                    'shift': first_shift,
                    'from_date': period['start'],
                    'to_date': period['end'],
                })

        return {'type': 'ir.actions.act_window_close'}

    def _get_month_ranges(self, start_date, end_date):
        """Generate month ranges between two dates"""
        months = []
        current_date = start_date

        while current_date <= end_date:
            if current_date.month == 12:
                next_month = current_date.replace(year=current_date.year + 1, month=1, day=1)
            else:
                next_month = current_date.replace(month=current_date.month + 1, day=1)

            month_end = min(next_month - timedelta(days=1), end_date)

            months.append({
                'start': current_date,
                'end': month_end
            })
            current_date = next_month

        return months

    def _get_week_ranges_respecting_months(self, start_date, end_date):
        """Generate weekly periods with remaining days merged into last week"""
        periods = []
        current_date = start_date

        while current_date <= end_date:
            # Get the last day of current month
            if current_date.month == 12:
                month_end = current_date.replace(year=current_date.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                month_end = current_date.replace(month=current_date.month + 1, day=1) - timedelta(days=1)

            month_end = min(month_end, end_date)

            # Calculate all full weeks in current month
            week_start = current_date
            remaining_days = (month_end - week_start).days + 1

            # Calculate number of full weeks (7 days each)
            full_weeks = remaining_days // 7

            # Create full weeks (excluding Fridays if needed)
            for week in range(full_weeks):
                week_end = week_start + timedelta(days=6)

                if self.exclude_fridays:
                    # Adjust week_end to be Thursday if Friday is excluded
                    if week_end.weekday() == 4:  # Friday
                        week_end -= timedelta(days=1)

                periods.append({
                    'start': week_start,
                    'end': week_end
                })
                week_start = week_end + timedelta(days=1)

            # Handle remaining days (merge with last week if < 7 days)
            if week_start <= month_end:
                remaining_period_end = month_end

                if self.exclude_fridays:
                    # Skip Fridays in remaining days
                    delta = (remaining_period_end - week_start).days
                    days_to_exclude = 0
                    for day in range(delta + 1):
                        current_day = week_start + timedelta(days=day)
                        if current_day.weekday() == 4:  # Friday
                            days_to_exclude += 1

                    if days_to_exclude > 0:
                        remaining_period_end -= timedelta(days=days_to_exclude)

                if remaining_period_end >= week_start:
                    if periods and periods[-1]['end'].month == month_end.month:
                        # Extend last week of this month to include remaining days
                        periods[-1]['end'] = remaining_period_end
                    else:
                        # Create a new period for remaining days
                        periods.append({
                            'start': week_start,
                            'end': remaining_period_end
                        })

            # Move to first day of next month
            current_date = month_end + timedelta(days=1)

        return periods

    def _get_daily_ranges(self, start_date, end_date):
        """Generate daily periods excluding Fridays if needed"""
        days = []
        current_date = start_date

        while current_date <= end_date:
            # Skip Fridays if exclude_fridays is True
            if self.exclude_fridays and current_date.weekday() == 4:
                current_date += timedelta(days=1)
                continue

            days.append({
                'start': current_date,
                'end': current_date
            })
            current_date += timedelta(days=1)

        return days