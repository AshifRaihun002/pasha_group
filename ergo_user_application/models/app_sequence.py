
from odoo import models


class UiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    # cron job to update sequence
    def app_sequence(self, names):
        
        records = self.sudo().search([('parent_id', '=', False)])
        records = sorted(records, key=lambda x: x.name)

        sequence = 11

        for rec in records:
            custom_sequence = names.get(rec.name, -1)
            if custom_sequence > -1:
                rec.sudo().sequence = custom_sequence
            else:
                rec.sudo().sequence = sequence
                sequence += 5
