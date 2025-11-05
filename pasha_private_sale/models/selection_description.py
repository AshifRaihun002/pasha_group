from odoo import fields, models, api


class QuotSelectionDescription(models.Model):
    _name = 'quotation.selection.description'
    _description = 'Quotation Selection Description'

    sale_order_id = fields.Many2one('sale.order', string='Sale Order')
    part_section = fields.Selection([
        ('Part-A', 'Part-A'),
        ('Part-B', 'Part-B'),
        ('Part-C', 'Part-C'),
        ('Part-D', 'Part-D'),
        ('Part-E', 'Part-E'),
        ('Part-F', 'Part-F'),
        ('Part-G', 'Part-G'),
        ('Part-H', 'Part-H'),
        ('Part-I', 'Part-I'),
        ('Part-J', 'Part-J'),
        ('Part-K', 'Part-K'),
        ('Part-L', 'Part-L'),
        ('Part-M', 'Part-M'),
        ('Part-N', 'Part-N'),
        ('Part-O', 'Part-O'),
        ('Part-P', 'Part-P'),
        ('Part-Q', 'Part-Q'),
        ('Part-R', 'Part-R'),
        ('Part-S', 'Part-S'),
        ('Part-T', 'Part-T'),
        ('Part-U', 'Part-U'),
        ('Part-V', 'Part-V'),
        ('Part-W', 'Part-W'),
        ('Part-X', 'Part-X'),
        ('Part-Y', 'Part-Y'),
        ('Part-Z', 'Part-Z')
    ], string='Quotation Section', required=True)
    description = fields.Char('Description', required=True)

    #     sale_order_id and part_section combination needs to be unique
    _sql_constraints = [
        (
            'uniq_sale_order_section',
            'unique(sale_order_id, part_section)',
            'Each Quotation Section must be unique per Sale Order!'
        ),
    ]
