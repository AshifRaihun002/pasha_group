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

    prorata_date = fields.Date(
        string='Prorata Date',
        compute='_compute_prorata_date', store=True, readonly=False,
        help='Starting date of the period used in the prorata calculation of the first depreciation',
        required=True, precompute=True,
        copy=True,
    )

    @api.depends('acquisition_date', 'company_id', 'prorata_computation_type')
    def _compute_prorata_date(self):
        for asset in self:
            if asset.prorata_computation_type == 'none' and asset.acquisition_date:
                fiscalyear_date = asset.company_id.compute_fiscalyear_dates(asset.acquisition_date).get('date_from')
                asset.prorata_date = False
            else:
                asset.prorata_date = False
