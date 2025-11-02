from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import timedelta
from odoo.exceptions import UserError, ValidationError
from datetime import date
import logging
_logger = logging.getLogger(__name__)



class SOProductionPlanning(models.Model):
    _name = 'so.production.planning'
    _description = 'Sales Order Production Planning'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    @api.onchange('planning_line_ids')
    def _onchange_planning_line_ids(self):
        """Validate all planning lines in real-time when they are added/edited"""
        if not self.planning_line_ids or not self.plan_start_date or not self.plan_end_date:
            return

        invalid_lines = []
        for line in self.planning_line_ids:
            if line.from_date and line.to_date:
                if (line.from_date > line.to_date or
                        line.from_date < self.plan_start_date or
                        line.to_date > self.plan_end_date):
                    invalid_lines.append(str(line.sequence or 'New'))

        if invalid_lines:
            return {
                'warning': {
                    'title': _('Invalid Dates Found'),
                    'message': _(
                        'The following lines have invalid dates: %s\nPlease correct them before proceeding.') % ', '.join(
                        invalid_lines)
                }
            }

    name = fields.Char(
        string='Reference',
        default='New',
        readonly=True,
        tracking=True
    )
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Order',
        required=True,
        tracking=True
    )
    project_id = fields.Many2one(
        'project.project',
        string="Project"
    )

    plan_start_date = fields.Date(
        string='Plan Start Date',
        default=fields.Date.today,
        tracking=True
    )
    plan_end_date = fields.Date(
        string='Plan End Date',
        default=fields.Date.today,
        tracking=True
    )

    user_id = fields.Many2one(
        'res.users',
        string='Planner',
        default=lambda self: self.env.user,
        tracking=True
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('done', 'Done'),
        ('cancel', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)

    planned_product_ids = fields.One2many('so.production.planning.product', 'so_planning_id', string='Planned Products')

    planning_line_ids = fields.One2many(
        'so.production.planning.line',
        'planning_id',
        string='Planning Lines'
    )

    mo_count = fields.Integer(
        string='Manufacturing Orders',
        compute='_compute_mo_count',
        store=True
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
        index=True
    )

    def print_plan_excel_report(self):
        self.ensure_one()

        wizard = self.env['production.planning.print.report.wizard'].create({
            'plan_ids': [(6, 0, [self.id])],
            'date_from': self.plan_start_date or date.today().replace(day=1),
            'date_to': self.plan_end_date or fields.Date.context_today(self),
        })
        return wizard.print_xl()

    def print_plan_pdf_report(self):
        self.ensure_one()
        # Create wizard record and call its PDF function
        wizard = self.env['production.planning.print.report.wizard'].create({
            'plan_ids': [(6, 0, [self.id])],
            'date_from': self.plan_start_date or date.today().replace(day=1),
            'date_to': self.plan_end_date or fields.Date.context_today(self),
        })
        return wizard.print_pdf()

    @api.depends('planning_line_ids.mrp_id')
    def _compute_mo_count(self):
        """Compute the number of manufacturing orders linked to this planning"""
        for planning in self:
            # Get all manufacturing orders from planning lines
            mo_records = planning.planning_line_ids.mapped('mrp_id').filtered(lambda x: x)

            # Collect all MO IDs including backorders
            all_mo_ids = set()

            for mo in mo_records:
                # Add the main MO
                all_mo_ids.add(mo.id)
                # Add any backorders
                if mo.backorder_ids:
                    all_mo_ids.update(mo.backorder_ids.ids)

            planning.mo_count = len(all_mo_ids)

    def action_view_mrp_orders(self):
        self.ensure_one()
        # Get original manufacturing orders from planning lines
        mo_records = self.planning_line_ids.mapped('mrp_id')

        mo_ids = mo_records.ids

        # Initialize list for backorder IDs
        back_mo_ids = []

        # Collect backorder IDs from each manufacturing order
        for mo in mo_records:
            back_mo_ids.extend(mo.backorder_ids.ids)

        # Combine original MO IDs and backorder IDs, removing duplicates
        all_mo_ids = list(set(mo_ids + back_mo_ids))

        return {
            'name': 'Manufacturing Orders',
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.production',
            'view_mode': 'list,form',
            'domain': [('id', 'in', all_mo_ids)],
            'target': 'current',
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('so.production.planning') or 'New'
        return super().create(vals_list)

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_draft(self):
        self.write({'state': 'draft'})


    # Add to SOProductionPlanning class in models
    def action_open_planning_wizard(self):
        self.ensure_one()
        if not self.planned_product_ids:
            raise UserError(_("Please add products to plan first."))
        return {
            'name': _('Generate Production Planning'),
            'type': 'ir.actions.act_window',
            'res_model': 'production.planning.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_planning_id': self.id},
        }

    def action_create_mo(self):
        return {
            'name': 'Select Products to Manufacture',
            'type': 'ir.actions.act_window',
            'res_model': 'mo.selection.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_planning_id': self.id, 'default_project_id': self.project_id.id},
        }

    def reset_to_draft(self):
        for rec in self:
            rec.state = 'draft'

    # @api.onchange('sale_order_id')
    # def _onchange_sale_order(self):
    #     self.planning_line_ids = False
    #     self.planned_product_ids = False
    #     if self.sale_order_id:
    #         self.project_id = self.sale_order_id.project_id
    #         lines = []
    #         product_lines = []
    #         for sol in self.sale_order_id.order_line.filtered(
    #                 lambda l: l.product_id.type in ['consu',] and l.product_id.bom_ids
    #         ):
    #
    #             product_lines.append((0, 0, {
    #                 'product_id': sol.product_id.id,
    #                 'quantity': sol.product_uom_qty,
    #                 'uom_id': sol.product_uom.id,
    #             }))
    #         # self.planning_line_ids = lines
    #         self.planned_product_ids = product_lines

    @api.onchange('sale_order_id')
    def _onchange_sale_order(self):
        self.planning_line_ids = False
        self.planned_product_ids = False
        if self.sale_order_id:
            self.project_id = self.sale_order_id.project_id
            product_lines = []

            # Dictionary to accumulate product data: {product_id: {'quantity': qty, 'uom_id': uom_id}}
            product_data = {}

            # Get all products from sale order lines that have BOMs
            for sol in self.sale_order_id.order_line.filtered(
                    lambda l: l.product_id.type in ['consu', ] and l.product_id.bom_ids
            ):
                # Add main product with SO UOM
                main_product_id = sol.product_id.id
                if main_product_id in product_data:
                    product_data[main_product_id]['quantity'] += sol.product_uom_qty
                else:
                    product_data[main_product_id] = {
                        'quantity': sol.product_uom_qty,
                        'uom_id': sol.product_uom.id
                    }

                # Stack for BOM processing: (product, quantity, uom)
                stack = [(sol.product_id, sol.product_uom_qty, sol.product_uom)]

                while stack:
                    current_product, current_qty, current_uom = stack.pop()

                    # Get BOM for current product
                    bom = self.env['mrp.bom'].search([
                        ('product_tmpl_id', '=', current_product.product_tmpl_id.id),
                        ('company_id', 'in', [False, self.company_id.id]),
                        ('type', '=', 'normal')
                    ], limit=1)

                    if not bom:
                        continue

                    # Process all components in this BOM
                    for bom_line in bom.bom_line_ids:
                        component_product = bom_line.product_id

                        # Calculate component quantity based on BOM ratio
                        # Convert current quantity to BOM UOM if needed
                        if current_uom != bom.product_uom_id:
                            qty_in_bom_uom = current_uom._compute_quantity(current_qty, bom.product_uom_id)
                        else:
                            qty_in_bom_uom = current_qty

                        # Calculate how many BOM units are needed
                        bom_units_needed = qty_in_bom_uom / bom.product_qty

                        # Calculate component quantity in component's UOM (as defined in BOM line)
                        component_qty = bom_line.product_qty * bom_units_needed
                        component_uom = bom_line.product_uom_id  # Use UOM from BOM line

                        # If component has BOM, add to quantities and process further
                        if component_product.bom_ids:
                            # Accumulate quantity for this semi-finished product with BOM UOM
                            if component_product.id in product_data:
                                # If UOM is different, we need to convert to existing UOM
                                existing_uom_id = product_data[component_product.id]['uom_id']
                                if component_uom.id != existing_uom_id:
                                    existing_uom = self.env['uom.uom'].browse(existing_uom_id)
                                    converted_qty = component_uom._compute_quantity(component_qty, existing_uom)
                                    product_data[component_product.id]['quantity'] += converted_qty
                                else:
                                    product_data[component_product.id]['quantity'] += component_qty
                            else:
                                product_data[component_product.id] = {
                                    'quantity': component_qty,
                                    'uom_id': component_uom.id  # Use UOM from BOM line
                                }

                            # Add to stack for further processing with the BOM UOM
                            stack.append((component_product, component_qty, component_uom))

            # Create final product lines
            for product_id, data in product_data.items():
                product_lines.append((0, 0, {
                    'product_id': product_id,
                    'quantity': data['quantity'],
                    'uom_id': data['uom_id'],  # Use the accumulated UOM (either from SO or BOM)
                }))
            product_lines.reverse()
            self.planned_product_ids = product_lines


class ProductionPlanningProduct(models.Model):
    _name = 'so.production.planning.product'
    _description = 'Production Planning Product Lines'

    so_planning_id = fields.Many2one('so.production.planning', string='Planning Reference', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(string='Quantity', required=True, default=1.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', required=True)



    def action_manufacturing_plan_wizard(self):
        self.ensure_one()
        spp_line = self.env['so.production.planning.line'].search(
            [
                ('planning_id', '=', self.so_planning_id.id),
                ('product_id', '=', self.product_id.id)
            ], order="id desc")
        date_from = self.so_planning_id.plan_start_date
        remaining_qty = self.quantity
        if spp_line:
            date_from = spp_line[0].to_date + timedelta(days=1)
            sum_line_qty = sum(spp_line.mapped('target_quantity'))
            remaining_qty = max(self.quantity - sum_line_qty, 0.0)

        return {
            'type': 'ir.actions.act_window',
            'name': 'Manufacturing Planning',
            'res_model': 'so.production.planning.product.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_so_planning_id': self.so_planning_id.id,
                'default_so_planning_line_id': self.id,
                'default_product_id': self.product_id.id,
                'default_quantity': remaining_qty,
                'default_uom_id': self.uom_id.id,
                'default_date_from': date_from,
            }
        }


class SOProductionPlanningLine(models.Model):
    _name = 'so.production.planning.line'
    _description = 'Production Planning Line'

    sequence = fields.Integer(string='Sequence', default=10)

    from_date = fields.Date(string='From Date', required=True)
    to_date = fields.Date(string='To Date', required=True)
    planning_id = fields.Many2one(
        'so.production.planning',
        string='Plan Reference',
        ondelete='cascade'
    )
    mrp_id = fields.Many2one(
        'mrp.production',
        string='Manufacturing Order',
        ondelete='cascade'
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True
    )
    target_quantity = fields.Float(
        string='Target Qty',
        digits='Product Unit of Measure',
        required=True
    )
    shift = fields.Many2one('planning.slot.template', string='Shift', required=True)
    initial_quantity = fields.Float(
        string='Initial Qty',
        digits='Product Unit of Measure'
    )
    remarks = fields.Text(string='Remarks')

    allowed_product_ids = fields.Many2many(
        'product.product',
        compute='_compute_allowed_products',
        string='Allowed Products'
    )

    @api.constrains('from_date', 'to_date', 'planning_id')
    def _check_date_range(self):
        for line in self:
            if line.planning_id and line.from_date and line.to_date:
                # Check if from_date is before planning's plan_start_date
                if line.from_date < line.planning_id.plan_start_date:
                    raise ValidationError(
                        _("From Date cannot be before the Planning's Start Date (%s)")
                        % line.planning_id.plan_start_date
                    )

                # Check if to_date is after planning's plan_end_date
                if line.to_date > line.planning_id.plan_end_date:
                    raise ValidationError(
                        _("To Date cannot be after the Planning's End Date (%s)")
                        % line.planning_id.plan_end_date
                    )

                # Check if from_date is after to_date
                if line.from_date > line.to_date:
                    raise ValidationError(
                        _("From Date cannot be after To Date")
                    )

    @api.onchange('from_date', 'to_date')
    def _onchange_dates(self):
        """Real-time validation for individual line dates"""
        if self.planning_id and self.from_date and self.to_date:
            planning = self.planning_id

            if self.from_date > self.to_date:
                self.from_date = False
                self.to_date = False

                return {
                    'warning': {
                        'title': _('Invalid Date Range'),
                        'message': _('From Date cannot be after To Date')
                    }
                }

            if self.from_date < planning.plan_start_date:
                self.from_date = False
                return {
                    'warning': {
                        'title': _('Date Too Early'),
                        'message': _('From Date cannot be before %s') % planning.plan_start_date
                    }
                }

            if self.to_date > planning.plan_end_date:
                self.to_date = False
                return {
                    'warning': {
                        'title': _('Date Too Late'),
                        'message': _('To Date cannot be after %s') % planning.plan_end_date
                    }
                }


    @api.depends('planning_id')
    def _compute_allowed_products(self):
        for line in self:
            if line.planning_id:
                line.allowed_product_ids = line.planning_id.planned_product_ids.mapped('product_id')
            else:
                line.allowed_product_ids = False

    @api.onchange('target_quantity')
    def _onchnage_taget_quantity(self):
        for rec in self:
            if rec.target_quantity:
                difference = rec.initial_quantity - rec.target_quantity
                if difference > 0:
                    plan_id = rec.env['so.production.planning'].search([('display_name', '=', rec.planning_id.name)], limit=1)
                    new_line_vals = {
                        'product_id': rec.product_id.id,
                        'target_quantity': difference,
                        'initial_quantity': difference,
                        'from_date': rec.from_date,
                        'to_date': rec.to_date,
                        'remarks': rec.remarks,
                        'planning_id': plan_id.id,
                    }
                    new_record = rec.create(new_line_vals)
                    rec.initial_quantity = rec.initial_quantity - difference
                    # rec.planning_id.planning_line_ids = [(0, 0, new_line_vals)]

                elif not rec.initial_quantity:
                    rec.initial_quantity = rec.target_quantity
                else:
                    raise ValidationError(
                        "Target quantity cannot be less than or equal to initial quantity."
                    )
