from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, date, timedelta
import calendar


class ProductionPlanningProductWizard(models.TransientModel):
    _name = 'so.production.planning.product.wizard'
    _description = 'Production Planning Product Lines Wizard'

    so_planning_id = fields.Many2one('so.production.planning', string='Manufacturing Planning Reference', readonly=True)
    so_planning_line_id = fields.Many2one('so.production.planning.product', string='Planning Line Reference',
                                          readonly=True)
    shift = fields.Many2one('planning.slot.template', string='Shift', required=True)

    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', readonly=True)
    quantity = fields.Float(string='Planned Quantity', required=True, default=1.0)

    date_from = fields.Date(string='From Date', required=True)
    date_to = fields.Date(string='To Date', required=True)

    remaining_quantity = fields.Float(
        string='Remaining Quantity',
        compute='_compute_remaining_quantity'
    )

    @api.depends('so_planning_line_id')
    def _compute_remaining_quantity(self):
        for wizard in self:
            if wizard.so_planning_line_id:
                spp_lines = self.env['so.production.planning.line'].search([
                    ('planning_id', '=', wizard.so_planning_id.id),
                    ('product_id', '=', wizard.product_id.id)
                ])
                total_planned_qty = sum(spp_lines.mapped('target_quantity'))
                wizard.remaining_quantity = wizard.so_planning_line_id.quantity - total_planned_qty
            else:
                wizard.remaining_quantity = 0.0

    # @api.constrains('date_from', 'date_to')
    # def _check_same_month(self):
    #     for wizard in self:
    #         if wizard.date_from and wizard.date_to:
    #             if wizard.date_from.month != wizard.date_to.month or wizard.date_from.year != wizard.date_to.year:
    #                 raise ValidationError(_("The 'From Date' and 'To Date' must be in the same month and year."))

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)

        planning_line_id = self.env.context.get('default_so_planning_line_id')
        if not planning_line_id:
            return defaults

        planning_line = self.env['so.production.planning.product'].browse(planning_line_id)
        planning = planning_line.so_planning_id

        # Find existing planning lines for this product
        existing_lines = self.env['so.production.planning.line'].search([
            ('planning_id', '=', planning.id),
            ('product_id', '=', planning_line.product_id.id)
        ], order='to_date desc')

        if existing_lines:
            last_line = existing_lines[0]
            last_date_to = last_line.to_date

            if not last_date_to:
                # fallback to planning start date if no to_date in last line
                defaults['date_from'] = planning.plan_start_date
                last_day = self._get_last_day_of_month(planning.plan_start_date)
                defaults['date_to'] = last_day
                return defaults

            # Check if last_date_to is last day of its month
            last_day_of_month = calendar.monthrange(last_date_to.year, last_date_to.month)[1]
            is_last_day = last_date_to.day == last_day_of_month

            if is_last_day:
                # Next month start
                next_month = (last_date_to.replace(day=1) + timedelta(days=32)).replace(day=1)
                defaults['date_from'] = next_month
                defaults['date_to'] = self._get_last_day_of_month(next_month)
            else:
                # Just next date
                next_date = last_date_to + timedelta(days=1)
                defaults['date_from'] = next_date
                defaults['date_to'] = self._get_last_day_of_month(next_date)
        else:
            # No existing lines - use planning start date
            if planning.plan_start_date:
                defaults['date_from'] = planning.plan_start_date
                defaults['date_to'] = self._get_last_day_of_month(planning.plan_start_date)

        return defaults

    def _get_last_day_of_month(self, date_obj):
        """Utility: return last date of month for given date."""
        last_day = calendar.monthrange(date_obj.year, date_obj.month)[1]
        return date(date_obj.year, date_obj.month, last_day)

    def action_confirm_plan(self):
        self.ensure_one()
        # Check date_from is not greater than date_to
        if self.date_from > self.date_to:
            raise UserError(_("'From Date' cannot be greater than 'To Date'."))

        if not self.so_planning_id:
            raise UserError(_("Production Planning is required."))

        if self.quantity <= 0:
            raise UserError(_("Quantity must be greater than zero."))

        if self.quantity > self.remaining_quantity:
            raise UserError(_("Planned quantity exceeds remaining available quantity."))

        # Check for date overlaps
        existing_lines = self.env['so.production.planning.line'].search([
            ('planning_id', '=', self.so_planning_id.id),
            ('product_id', '=', self.product_id.id)
        ])

        overlapping_lines = existing_lines.filtered(
            lambda l: (
                    (self.date_from <= l.to_date) and
                    (self.date_to >= l.from_date) and
                    (self.shift.id == l.shift.id)
            )
        )

        if overlapping_lines:
            raise UserError(
                _("Date range overlaps with existing planned lines. Please choose a non-overlapping period."))

        self.env['so.production.planning.line'].create({
            'planning_id': self.so_planning_id.id,
            'product_id': self.product_id.id,
            'target_quantity': self.quantity,
            'from_date': self.date_from,
            'to_date': self.date_to,
            'shift': self.shift.id
        })

        return {'type': 'ir.actions.act_window_close'}