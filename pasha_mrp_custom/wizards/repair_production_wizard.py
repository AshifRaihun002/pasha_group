from odoo import models, fields, api
from odoo.exceptions import UserError


class RepairProductSelectionWizard(models.TransientModel):
    _name = 'repair.product.selection.wizard'
    _description = 'Select Product for Repair'

    sale_order_id = fields.Many2one('sale.order', string='Sale Order', readonly=True)
    product_line_id = fields.Many2one(
        'sale.order.line',
        string='Select Product',
        domain="[('order_id', '=', sale_order_id), ('product_id.type', '=', 'consu')]",
        required=True
    )

    @api.model
    def default_get(self, fields_list):
        res = super(RepairProductSelectionWizard, self).default_get(fields_list)
        if self._context.get('active_id'):
            res['sale_order_id'] = self._context['active_id']
        return res

    def action_create_repair(self):
        self.ensure_one()
        sale_order = self.sale_order_id
        product_line = self.product_line_id

        # Create repair order
        repair_vals = {
            'repair_sale_id': sale_order.id,
            'partner_id': sale_order.partner_id.id,
            'project_id': sale_order.project_id.id,
            'product_id': product_line.product_id.id,
            'product_uom': product_line.product_uom.id,
            'location_id': self.env['stock.location'].search([('usage', '=', 'production')], limit=1).id,
            'location_dest_id': self.env['stock.location'].search([('usage', '=', 'customer')], limit=1).id,
            # 'invoice_method': 'after_repair',
            # 'guarantee_limit': False,
            'exception_repair': True
        }

        repair_order = self.env['repair.order'].create(repair_vals)

        # Return action to open the repair order
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'repair.order',
            'res_id': repair_order.id,
            'view_mode': 'form',
            'target': 'current',
            'context': {'default_repair_sale_id': sale_order.id},
        }