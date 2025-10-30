from odoo import models, fields, api


class AccountAsset(models.Model):
    _inherit = 'account.asset'

    # New field for Opening Assets
    accumulated_depreciation = fields.Monetary(
        string="Accumulated Depreciation",
        currency_field='currency_id',
        help="Used when entering an opening asset with existing depreciation"
    )
    
    # New field for Serial Number
    serial_number = fields.Char(
        string="Asset Code",
        help="Serial number of the asset"
    )
