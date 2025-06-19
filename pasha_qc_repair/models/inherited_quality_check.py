from odoo import models, fields, _


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    custom_state = fields.Selection([
        ('scrap', 'Scrap'),
        ('to_repair', 'To Repair'),
        ('repaired', 'Repaired'),
    ], string='Repair Status', default=False)

    def action_create_custom_repair(self):
        self.ensure_one()
        for rec in self:
            rec.custom_state = 'to_repair'

        return {
            'type': 'ir.actions.act_window',
            'name': _('Create Repair'),
            'res_model': 'qc.repair.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_quality_check_id': self.id,
                'default_product_id': self.product_id.id,
                'default_failed_qty': self.qty_line,
                'default_location_id': self.picking_id.location_id.id,
                'default_qty_repair': self.qty_line,
                'default_actual_failed_qty': self.qty_line,
            },
        }

    def action_scrap(self):
        self.ensure_one()

        if not self.lot_id:
            # No lot: open wizard to input failed qty
            return {
                'type': 'ir.actions.act_window',
                'name': _('Scrap Quantity'),
                'res_model': 'qc.scrap.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_quality_check_id': self.id,
                    'default_product_id': self.product_id.id,
                    'default_failed_qty': self.qty_line,
                    'default_actual_failed_qty': self.qty_line,
                    'default_location_id': self.picking_id.location_id.id,
                }
            }
        else:
            # Lot exists: create stock.scrap directly
            scrap = self.env['stock.scrap'].create({
                'product_id': self.product_id.id,
                'lot_id': self.lot_id.id,
                # 'product_uom_id': self.product_uom_id.id,
                'location_id': self.picking_id.location_id.id,
                'scrap_qty': self.qty_tested,
                'origin': f"Quality Check #{self.name}",
                'company_id': self.company_id.id,
            })
            # self.custom_state = 'scrap'
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'stock.scrap',
                'res_id': scrap.id,
                'view_mode': 'form',
                'target': 'current',
            }
