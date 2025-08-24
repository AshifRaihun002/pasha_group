from odoo import fields, models, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'
    uploaded_ext_doc_id = fields.Many2one('stock.picking', string='External Attaches')