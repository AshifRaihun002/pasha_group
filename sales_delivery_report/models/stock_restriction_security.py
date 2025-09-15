from odoo import models, api, _
from odoo.exceptions import AccessError

class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group('sales_delivery_report.grp_cap_wh_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_wh_create_edit'):
            raise AccessError(_("You do not have permission to create Stock Warehouses !"))
        return super().create(vals_list)

    def write(self, vals):
        if self.env.user.has_group('sales_delivery_report.grp_cap_wh_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_wh_create_edit'):
            raise AccessError(_("You do not have permission to modify Stock Warehouses !"))
        return super().write(vals)


class StockLocation(models.Model):
    _inherit = "stock.location"

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group('sales_delivery_report.grp_cap_wh_location_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_wh_location_create_edit'):
            raise AccessError(_("You do not have permission to create Stock Locations !"))
        return super().create(vals_list)

    def write(self, vals):
        if self.env.user.has_group('sales_delivery_report.grp_cap_wh_location_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_wh_location_create_edit'):
            raise AccessError(_("You do not have permission to modify Stock Locations."))
        return super().write(vals)
