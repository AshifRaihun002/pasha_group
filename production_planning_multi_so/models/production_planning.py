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

    # Computed fields
    total_products = fields.Integer(string='Total Products', compute='_compute_totals')
    planned_hours = fields.Float(string='Planned Hours', compute='_compute_totals')

    @api.depends('sales_order_ids', 'manufacturing_order_ids')
    def _compute_totals(self):
        for record in self:
            record.total_products = len(record.sales_order_ids.mapped('order_line.product_id'))
            record.planned_hours = sum(record.manufacturing_order_ids.mapped('workorder_ids.duration_expected'))

    def action_confirm(self):
        self.write({'state': 'confirmed'})

    def action_done(self):
        self.write({'state': 'done'})

    def action_cancel(self):
        self.write({'state': 'cancel'})

    def action_draft(self):
        self.write({'state': 'draft'})

    def action_create_mo(self):
        # Logic to create manufacturing orders from selected sales orders
        mo_list = []
        for so in self.sales_order_ids:
            for line in so.order_line.filtered(lambda l: l.product_id.type in ['product', 'consu']):
                mo = self.env['mrp.production'].create({
                    'product_id': line.product_id.id,
                    'product_qty': line.product_uom_qty,
                    'product_uom_id': line.product_uom.id,
                    'origin': so.name,
                    'planning_id': self.id,
                })
                mo_list.append(mo.id)
        self.manufacturing_order_ids = [(6, 0, mo_list)]
        return True