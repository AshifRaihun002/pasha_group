from odoo import models, fields, api


class ProductionPlanning(models.Model):
    _name = 'production.planning'
    _description = 'Production Planning'

    name = fields.Char(string='Reference', required=True,
                       default=lambda self: self.env['ir.sequence'].next_by_code('production.planning'))
    date = fields.Date(string='Planning Date', default=fields.Date.today)
    user_id = fields.Many2one('res.users', string='Planner', default=lambda self: self.env.user)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirmed', 'Confirmed'),
        ('done', 'Done'),
        ('cancel', 'Cancelled'),
    ], string='Status', default='draft')

    # Relations
    sales_order_ids = fields.Many2many('sale.order', string='Sales Orders')
    manufacturing_order_ids = fields.One2many('mrp.production', 'planning_id', string='Manufacturing Orders')
    planned_product_ids = fields.One2many('production.planning.product', 'planning_id', string='Planned Products')

    # Computed fields
    total_products = fields.Integer(string='Total Products', compute='_compute_totals')
    planned_hours = fields.Float(string='Planned Hours', compute='_compute_totals')
    is_planned = fields.Boolean(string='Is Planned?', default=False)

    @api.depends('sales_order_ids', 'manufacturing_order_ids')
    def _compute_totals(self):
        for record in self:
            record.total_products = len(record.sales_order_ids.mapped('order_line.product_id'))
            record.planned_hours = sum(record.manufacturing_order_ids.mapped('workorder_ids.duration_expected'))

    def action_confirm(self):
        """Create planned products when confirming"""
        self.write({'state': 'confirmed'})
        self._create_planned_products()

    def _create_planned_products(self):
        """Create planned product lines from sales orders"""
        self.planned_product_ids.unlink()  # Clear existing lines

        products = {}
        # Aggregate quantities by product
        for so in self.sales_order_ids:
            for line in so.order_line.filtered(lambda l: l.product_id.type in ['product', 'consu']):
                product_id = line.product_id.id
                if product_id in products:
                    products[product_id]['quantity'] += line.product_uom_qty
                else:
                    products[product_id] = {
                        'product_id': line.product_id.id,
                        'quantity': line.product_uom_qty,
                        'uom_id': line.product_uom.id,
                        'sale_line_id': line.id
                    }

        # Create planned product lines
        for vals in products.values():
            self.env['production.planning.product'].create({
                'planning_id': self.id,
                'product_id': vals['product_id'],
                'quantity': vals['quantity'],
                'uom_id': vals['uom_id'],
                'sale_line_id': vals['sale_line_id']
            })

    def action_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_create_mo(self):
        """Create manufacturing orders from planned products"""
        self.is_planned = True
        mo_list = []

        for product in self.planned_product_ids:
            mo = self.env['mrp.production'].create({
                'product_id': product.product_id.id,
                'product_qty': product.quantity,
                'date_start': self.date,
                'product_uom_id': product.uom_id.id,
                'origin': product.sale_line_id.order_id.name,
                'planning_id': self.id,
            })
            mo_list.append(mo.id)

        self.manufacturing_order_ids = [(6, 0, mo_list)]
        return True


class ProductionPlanningProduct(models.Model):
    _name = 'production.planning.product'
    _description = 'Production Planning Product Lines'

    planning_id = fields.Many2one('production.planning', string='Planning Reference', ondelete='cascade')
    product_id = fields.Many2one('product.product', string='Product', required=True)
    quantity = fields.Float(string='Quantity', required=True, default=1.0)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', required=True)
    sale_line_id = fields.Many2one('sale.order.line', string='Sale Order Line')