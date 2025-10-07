from odoo import models, fields, api
from datetime import date


class LocationInventoryWizard(models.TransientModel):
    _name = 'location.inventory.wizard'
    _description = 'Location Inventory Report Wizard'

    company_id = fields.Many2one("res.company", string="Company", required=True, default=lambda self: self.env.company)
    warehouse_id = fields.Many2one(
        'stock.warehouse',
        string='Warehouse',
        required=True
    )
    location_id = fields.Many2one(
        'stock.location',
        string='Location',
        domain="[('warehouse_id', '=', warehouse_id), ('usage', '=', 'internal')]"
    )
    # show_zero_quantity = fields.Boolean(
    #     string='Show Items with Zero Quantity',
    #     default=False
    # )
    category_id = fields.Many2one(
        'product.category',
        string='Product Category'
    )

    @api.onchange('warehouse_id')
    def _onchange_warehouse_id(self):
        if self.warehouse_id:
            return {'domain': {
                'location_id': [('warehouse_id', '=', self.warehouse_id.id), ('usage', '=', 'internal')]
            }}
        else:
            return {'domain': {'location_id': []}}

    def action_print_report(self):
        self.ensure_one()
        report_data = self._get_inventory_data()

        data = {
            'warehouse_id': self.warehouse_id.id,
            'warehouse': self.warehouse_id,
            'location_id': self.location_id.id,
            'location': self.location_id,
            # 'show_zero_quantity': self.show_zero_quantity,
            'category_id': self.category_id.id if self.category_id else False,
            'doc_ids': self.ids,
            'doc_model': self._name,
            'docs': self,
            'report_data': report_data,
            'current_date': date.today(),
            'format_currency': self._format_currency,

        }

        return self.env.ref('pasha_production_report.report_action_location_inventory').report_action(self, data=data)

    def _get_inventory_data(self):
        domain = [
            ('location_id.warehouse_id', '=', self.warehouse_id.id),
        ]

        if self.location_id:
            domain.append(('location_id', '=', self.location_id.id))

        if self.category_id:
            domain.append(('product_id.categ_id', '=', self.category_id.id))

        # Get all quants for the selected location(s)
        quants = self.env['stock.quant'].search(domain)

        # Group by product and location
        inventory_data = {}
        for quant in quants:
            product_id = quant.product_id.id
            location_id = quant.location_id.id

            if product_id not in inventory_data:
                inventory_data[product_id] = {
                    'product': quant.product_id,
                    'locations': {}
                }

            if location_id not in inventory_data[product_id]['locations']:
                inventory_data[product_id]['locations'][location_id] = {
                    'location': quant.location_id,
                    'quantity': 0,
                    'reserved_quantity': 0
                }

            inventory_data[product_id]['locations'][location_id]['quantity'] += quant.quantity
            inventory_data[product_id]['locations'][location_id]['reserved_quantity'] += quant.reserved_quantity

        # Prepare final report data
        report_data = []
        for product_data in inventory_data.values():
            for location_data in product_data['locations'].values():
                available_qty = location_data['quantity'] - location_data['reserved_quantity']

                report_data.append({
                    'product_code': product_data['product'].default_code or '',
                    'product_name': product_data['product'].name,
                    'product_category': product_data['product'].categ_id.name,
                    'location_name': location_data['location'].complete_name,
                    'quantity': location_data['quantity'],
                    'reserved_quantity': location_data['reserved_quantity'],
                    'available_quantity': available_qty,
                    'uom': product_data['product'].uom_id.name,
                    'cost_price': product_data['product'].standard_price,
                    'total_value': product_data['product'].standard_price * location_data['quantity']
                })

        # Sort by product name
        report_data.sort(key=lambda x: x['product_name'])

        return report_data

    def _format_currency(self, value, digits=2):
        """Helper method to format currency values"""
        if value is None:
            return "0.00"
        return "{:,.{}f}".format(value, digits)