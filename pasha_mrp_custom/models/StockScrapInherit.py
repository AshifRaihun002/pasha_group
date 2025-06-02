from odoo import models, fields, api, _


class StockScrap(models.Model):
    _inherit = 'stock.scrap'

    action_type = fields.Selection([
        ('move_to_scrap', 'Move to Scrap Location'),
        ('inventory_loss', 'Inventory Loss')],
        string='Action Type',
        default='move_to_scrap',
        required=True)

    warehouse_id = fields.Many2one(
        'stock.warehouse', 'Warehouse',
        compute='_compute_warehouse', store=True,
        help="Technical field to determine the warehouse from the location")

    @api.depends('location_id')
    def _compute_warehouse(self):
        for scrap in self:
            scrap.warehouse_id = self.env['stock.warehouse'].search([
                ('lot_stock_id', 'parent_of', scrap.location_id.id),
                ('company_id', '=', scrap.company_id.id)
            ], limit=1)

    def _get_warehouse_scrap_location(self):
        """Get or create the scrap location for the warehouse"""
        self.ensure_one()
        if not self.warehouse_id:
            return False

        # Find existing scrap location
        scrap_location = self.env['stock.location'].search([
            ('scrap_location', '=', True),
            ('location_id', '=', self.warehouse_id.view_location_id.id),
            ('company_id', '=', self.company_id.id)
        ], limit=1)

        if not scrap_location:
            # Create new scrap location if none exists
            scrap_location = self.env['stock.location'].create({
                'name': _('Scrap'),
                'usage': 'internal',
                'location_id': self.warehouse_id.view_location_id.id,
                'company_id': self.company_id.id,
                'scrap_location': True,
            })
            self.warehouse_id.scrap_location_id = scrap_location

        return scrap_location

    def _get_warehouse_inventory_location(self):
        """Get or create the inventory adjustment location for the warehouse"""
        self.ensure_one()
        if not self.warehouse_id:
            return False

        # Find existing inventory location
        inventory_location = self.env['stock.location'].search([
            ('usage', '=', 'inventory'),
            ('location_id', '=', self.warehouse_id.view_location_id.id),
            ('company_id', '=', self.company_id.id)
        ], limit=1)

        if not inventory_location:
            # Create new inventory location if none exists
            inventory_location = self.env['stock.location'].create({
                'name': _('Inventory Adjustment'),
                'usage': 'inventory',
                'location_id': self.warehouse_id.view_location_id.id,
                'company_id': self.company_id.id,
            })

        return inventory_location

    @api.onchange('action_type')
    def _onchange_action_type(self):
        for scrap in self:
            if scrap.action_type == 'move_to_scrap':
                scrap.scrap_location_id = scrap._get_warehouse_scrap_location()
            elif scrap.action_type == 'inventory_loss':
                scrap.scrap_location_id = scrap._get_warehouse_inventory_location()

    def _prepare_move_values(self):
        vals = super()._prepare_move_values()
        vals['location_dest_id'] = self.scrap_location_id.id
        return vals