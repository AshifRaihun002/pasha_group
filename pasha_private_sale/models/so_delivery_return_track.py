from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    returned_delivery_count = fields.Integer(
        string="Returned Deliveries",
        compute="_compute_returned_delivery_count",
        store=False
    )

    # Todo: need to functional development for view returning

    def _get_returned_pickings(self):
        self.ensure_one()
        return_pickings = self.picking_ids.filtered(
            lambda p: p.picking_type_code == 'incoming'
                      and any(m.origin_returned_move_id for m in p.move_ids)
        )

        backorders = return_pickings.mapped('backorder_ids').filtered(
            lambda p: any(m.origin_returned_move_id for m in p.move_ids)
        )
        return return_pickings | backorders

    @api.depends('picking_ids.move_ids.origin_returned_move_id', 'picking_ids.backorder_id')
    def _compute_returned_delivery_count(self):
        for order in self:
            order.returned_delivery_count = len(order._get_returned_pickings())

    def action_view_returned_deliveries(self):
        self.ensure_one()
        return self._get_action_view_picking(self._get_returned_pickings())

    def _get_action_view_picking(self, pickings):

        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_picking_tree_all")

        if len(pickings) > 1:
            action['domain'] = [('id', 'in', pickings.ids)]
        elif pickings:
            form_view = [(self.env.ref('stock.view_picking_form').id, 'form')]
            if 'views' in action:
                action['views'] = form_view + [
                    (state, view) for state, view in action['views'] if view != 'form'
                ]
            else:
                action['views'] = form_view
            action['res_id'] = pickings.id
            action['domain'] = [('id', '=', pickings.id)]

        # prepare defaults
        picking_id = pickings.filtered(lambda l: l.picking_type_id.code == 'incoming')[:1] or pickings[:1]
        if picking_id:
            action['context'] = dict(
                default_partner_id=self.partner_id.id,
                default_picking_type_id=picking_id.picking_type_id.id,
                default_origin=self.name,
                default_group_id=picking_id.group_id.id,
            )
        return action
