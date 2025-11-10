from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import datetime, time



class MoSelectionWizard(models.TransientModel):
    _name = 'mo.selection.wizard'
    _description = 'Select Products to Manufacture'

    planning_id = fields.Many2one(
        'so.production.planning',
        string='Production Planning',
        required=True
    )
    product_ids = fields.Many2many(
        'product.product',
        string='Products to Manufacture'
    )
    split_automatically = fields.Boolean(
        string='Auto-Split by Planning',
        default=True,
        help="Automatically split MO quantities according to planning lines"
    )

    allowed_product_ids = fields.Many2many(
        'product.product',
        compute='_compute_allowed_products',
        string='Allowed Products'
    )

    @api.depends('planning_id')
    def _compute_allowed_products(self):
        for wizard in self:
            wizard.allowed_product_ids = self.planning_id.planned_product_ids.mapped('product_id')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if self.env.context.get('active_id'):
            res['planning_id'] = self.env.context['active_id']
        return res

    @api.onchange('planning_id')
    def _onchange_planning_id(self):
        if self.planning_id:
            product_ids = self.planning_id.planning_line_ids.mapped('product_id').ids
            return {'domain': {'product_ids': [('id', 'in', product_ids)]}}
        return {'domain': {'product_ids': []}}

    def action_confirm(self):
        self.ensure_one()
        if not self.product_ids:
            raise UserError(_("Please select at least one product to create Manufacturing Orders."))

        mo_list = []
        for product in self.product_ids:
            # Get all planning lines for this product
            planning_lines = self.planning_id.planning_line_ids.filtered(
                lambda l: l.product_id == product
            )
            planned_products = self.planning_id.planned_product_ids.filtered(
                lambda l: l.product_id == product
            )

            if not planning_lines:
                continue
            print(min(planning_lines.mapped('from_date')), '*************')
            # Create MO with aggregated data
            mo = self.env['mrp.production'].create({
                'product_id': product.id,
                'product_qty': sum(planned_products.mapped('quantity')),
                'product_uom_id': product.uom_id.id,
                'origin': f"{self.planning_id.name}/{self.planning_id.sale_order_id.name}",
                'date_start': min(planning_lines.mapped('from_date')),
                'so_planning_id': self.planning_id.id,
                'is_planned': True,
            })

            # Link planning lines to MO
            planning_lines.write({'mrp_id': mo.id})

            # Automatically split the MO if enabled
            if self.split_automatically:
                self._auto_split_mo(mo, planning_lines)

            mo_list.append(mo.id)

        if not mo_list:
            return {'type': 'ir.actions.act_window_close'}

        if len(mo_list) == 1:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'mrp.production',
                'view_mode': 'form',
                'res_id': mo_list[0],
                'target': 'current',
            }
        else:
            return {
                'name': 'Manufacturing Orders',
                'type': 'ir.actions.act_window',
                'res_model': 'mrp.production',
                'view_mode': 'list,form',
                'domain': [('id', 'in', mo_list)],
                'target': 'current',
            }

    # def _auto_split_mo(self, mo, planning_lines):
    #     """Automatically split MO according to planning lines - Simple approach"""
    #
    #     # Prepare the quantities
    #     quantities = []
    #     date_times = []
    #     user_ids = []
    #
    #     for line in planning_lines:
    #         start_time_float = line.shift.start_time
    #         start_hours = int(start_time_float)
    #         start_minutes = int((start_time_float - start_hours) * 60)
    #
    #         combined_datetime = datetime(
    #             year=line.from_date.year,
    #             month=line.from_date.month,
    #             day=line.from_date.day,
    #             hour=start_hours,
    #             minute=start_minutes
    #         )
    #
    #         quantities.append(line.target_quantity)
    #         date_times.append(combined_datetime)
    #         user_ids.append(self.env.user.id)  # Store user ID directly
    #
    #     # Perform the split
    #     all_mos = mo._split_productions({mo: quantities})
    #
    #     # Update all MOs with correct dates using ORM
    #     for i, split_mo in enumerate(all_mos):
    #         if i < len(date_times):
    #             split_mo.write({
    #                 'date_start': date_times[i],
    #                 'user_id': user_ids[i],
    #             })
    #
    #             # Update the corresponding planning line
    #             if i < len(planning_lines):
    #                 planning_lines[i].write({
    #                     'mrp_id': split_mo.id
    #                 })
    #
    #             print(f"Updated MO {split_mo.name} with date_start: {split_mo.date_start}")
    #
    #     return all_mos

    def _auto_split_mo(self, mo, planning_lines):
        """Automatically split MO according to planning lines - Simple approach"""

        # Prepare the quantities
        quantities = []
        date_times = []
        user_ids = []

        for line in planning_lines:
            # Convert float time to proper time object
            start_time_float = line.shift.start_time
            start_hours = int(start_time_float)
            start_minutes = int(round((start_time_float - start_hours) * 60))

            # Ensure minutes don't exceed 59
            if start_minutes >= 60:
                start_hours += 1
                start_minutes = 0

            # Create time object
            start_time = time(hour=start_hours, minute=start_minutes)

            # Combine date from planning line with time from shift
            combined_datetime = datetime.combine(
                line.from_date,
                start_time
            )

            quantities.append(line.target_quantity)
            date_times.append(combined_datetime)
            user_ids.append(self.env.user.id)

        # Perform the split
        all_mos = mo._split_productions({mo: quantities})
        print(all_mos, 'm-0000000000000000')


        # Update all MOs with correct dates using ORM
        for i, split_mo in enumerate(all_mos):
            if i < len(date_times):
                print(date_times[i], '*************************')
                split_mo.write({
                    'date_start': date_times[i],
                    'user_id': user_ids[i],
                })
                split_mo.date_start = date_times[i]

                # Update the corresponding planning line
                if i < len(planning_lines):
                    planning_lines[i].write({
                        'mrp_id': split_mo.id
                    })

                print(f"Updated MO {split_mo.name} with date_start: {split_mo.date_start}")

        return all_mos
