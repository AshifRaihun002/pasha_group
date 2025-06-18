from odoo import models, fields


class QualityCheck(models.Model):
    _inherit = 'quality.check'

    custom_state = fields.Selection([
        ('scrap', 'Scrap'),
        ('to_repair', 'To Repair'),
        ('repaired', 'Repaired'),
    ], string='Repair Status', default=False)

    def action_create_custom_repair(self):
        for rec in self:
            rec.custom_state = 'to_repair'
            # optionally, trigger a repair order wizard or logic

    def action_scrap(self):
        for rec in self:
            rec.custom_state = 'scrap'
