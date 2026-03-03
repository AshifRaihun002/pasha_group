from email.policy import default

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrderInherit(models.Model):
    _inherit = 'sale.order'

    planning_ids = fields.One2many(
        'so.production.planning',
        'sale_order_id',
        string='Planning'
    )

    planning_count = fields.Integer(
        string='Planning Count',
        compute='_compute_planning_count'
    )
    is_project_created = fields.Boolean(string="Is Project Created?", default=False)
    is_project_closed = fields.Boolean(string="Is Project Closed?", default=False)

    def _compute_planning_count(self):
        for order in self:
            order.planning_count = len(order.planning_ids)

    def action_view_plannings(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Plannings'),
            'res_model': 'so.production.planning',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.planning_ids.ids)],
            'context': {
                'default_sale_order_id': self.id,
            }
        }

    def action_create_planning(self):
        self.ensure_one()
        planning_vals = {
            'sale_order_id': self.id,
        }
        planning = self.env['so.production.planning'].create(planning_vals)

        planning._onchange_sale_order()
        return {
            'name': _('planning'),
            'type': 'ir.actions.act_window',
            'res_model': 'so.production.planning',
            'res_id': planning.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_close_project(self):
        for rec in self:
            if rec.project_id:
                rec.project_id.write({'stage_id': 3})
                rec.is_project_closed = True

    repair_order_ids = fields.One2many(
        'repair.order', 'sale_order_id',
        string='Repair Orders'
    )
    repair_order_count = fields.Integer(
        string='Repair Orders Count',
        compute='_compute_repair_order_count'
    )
    total_repair_adjustment = fields.Float(
        string='Total Repair Adjustments',
        compute='_compute_repair_adjustments',
        store=True
    )

    @api.depends('repair_order_ids', 'repair_order_ids.state')
    def _compute_repair_order_count(self):
        for order in self:
            order.repair_order_count = len(order.repair_order_ids.filtered(
                lambda r: r.state != 'cancel'
            ))

    @api.depends('repair_order_ids', 'repair_order_ids.repair_adjustment_amount')
    def _compute_repair_adjustments(self):
        for order in self:
            order.total_repair_adjustment = sum(
                order.repair_order_ids.filtered(
                    lambda r: r.state in ['done', '2binvoiced']
                ).mapped('repair_adjustment_amount')
            )

    def action_view_repair_orders(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('repair.action_repair_order_tree')
        action['domain'] = [('id', 'in', self.repair_order_ids.ids)]
        action['context'] = {'default_repair_sale_id': self.id}
        return action

    def make_repair(self):
        self.ensure_one()

        # Check if there are product type items in the sale order
        product_lines = self.order_line.filtered(
            lambda l: l.product_id.type == 'consu'
        )

        if not product_lines:
            raise UserError(_("No products found in this sale order that can be repaired."))

        # If only one product line, create repair directly
        if len(product_lines) == 1:
            repair_vals = {
                'repair_sale_id': self.id,
                'partner_id': self.partner_id.id,
                'product_id': product_lines[0].product_id.id,
                'product_uom': product_lines[0].product_uom.id,
                'project_id': self.project_id.id,
                'sale_order_id': self.id,
                'location_id': self.env['stock.location'].search([('usage', '=', 'production')], limit=1).id,
                'location_dest_id': self.env['stock.location'].search([('usage', '=', 'customer')], limit=1).id,
                'exception_repair': True
            }

            repair_order = self.env['repair.order'].create(repair_vals)

            return {
                'type': 'ir.actions.act_window',
                'res_model': 'repair.order',
                'res_id': repair_order.id,
                'view_mode': 'form',
                'target': 'current',
                'context': {'default_repair_sale_id': self.id},
            }
        else:
            # Multiple products - show selection wizard
            return {
                'type': 'ir.actions.act_window',
                'name': _('Select Product for Repair'),
                'res_model': 'repair.product.selection.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {'active_id': self.id},
            }

    def action_mark_project_lost(self):
        """Mark the linked project as lost and archive it along with analytic account"""
        for order in self:
            if not order.project_id:
                raise UserError(_("No project linked to this sale order."))

            # Update project state to 'lost'
            order.project_id.write({
                'stage_id': self.env.ref('pasha_mrp_custom.project_stage_lost').id
            })

            # Archive the project and its analytic account
            order.project_id.write({'active': False})
            if order.project_id.account_id:
                order.project_id.account_id.write({'active': False})

            # Update sale order field to indicate project is lost
            order.write({'is_project_closed': True})

        return True
    # @api.model_create_multi
    # def create(self, vals_list):
    #     # First create the sale orders without handling projects
    #     orders = super(SaleOrderInherit, self).create(vals_list)
    #
    #     # Now handle project creation for each order
    #     for order in orders:
    #         if not order.project_id:
    #             self._create_project_for_so(order)
    #
    #     return orders
    #
    # def write(self, vals):
    #     # Handle project removal case
    #     if 'project_id' in vals and not vals['project_id']:
    #         for order in self:
    #             self._create_project_for_so(order)
    #             vals['project_id'] = order.project_id.id
    #
    #     return super(SaleOrderInherit, self).write(vals)
    #
    # def _create_project_for_so(self, order):
    #     """Helper method to create project for sale order"""
    #     if not order.partner_id:
    #         raise UserError(_("Customer is required to create a project."))
    #
    #     # Use the actual SO name now that it's created
    #     project_name = f"{order.partner_id.name} - {order.name}"
    #
    #     # Check for existing project with the same name
    #     existing_project = self.env['project.project'].search([
    #         ('name', '=', project_name)
    #     ], limit=1)
    #
    #     if existing_project:
    #         order.project_id = existing_project
    #     else:
    #         # Create new project
    #         project_vals = {
    #             'name': project_name,
    #             'partner_id': order.partner_id.id,
    #             # Add any other default project values you need
    #         }
    #         project = self.env['project.project'].create(project_vals)
    #         order.project_id = project
    #     return True




class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # Cost Plus Pricing field
    cost_plus_id = fields.Many2one(
        'product.cost.plus',
        string='Product Price List',
        domain="[('product_id', '=', product_id), ('active', '=', True)]",
        help='Select a cost plus pricing configuration for this product. If selected, its price will be used instead of the list price.'
    )


    recent_price = fields.Float()



    @api.onchange('product_id', 'product_uom', 'product_uom_qty')
    def _compute_price_unit(self):
        """Override to use cost plus pricing if available"""
        # First call super to handle standard pricing logic
        super(SaleOrderLine, self)._compute_price_unit()

        # Then override with cost plus pricing if configured on the line
        for line in self:
            if line.cost_plus_id:
                # Use cost plus price from the selected cost plus record
                line.price_unit = line.cost_plus_id.unit_price

    @api.onchange('cost_plus_id')
    def _onchange_cost_plus_id(self):
        """Update price unit when cost plus is selected"""
        for line in self:
            if line.cost_plus_id:
                line.price_unit = line.cost_plus_id.unit_price
