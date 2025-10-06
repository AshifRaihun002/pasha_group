from odoo import models, api, _
from odoo.exceptions import AccessError, UserError

class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    @api.model_create_multi
    def create(self, vals_list):
        # if self.env.user.has_group('sales_delivery_report.grp_cap_wh_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_wh_create_edit'):
        user = self.env.context.get('uid') and self.env['res.users'].browse(self.env.context['uid'])
        if user and not user.has_group('sales_delivery_report.grp_cap_wh_create_edit'):
            raise AccessError(_("You do not have permission to create Stock Warehouses !"))
        return super().create(vals_list)

    def write(self, vals):
        user = self.env.context.get('uid') and self.env['res.users'].browse(self.env.context['uid'])
        if user and user.has_group('sales_delivery_report.grp_cap_wh_read') and not user.has_group('sales_delivery_report.grp_cap_wh_create_edit'):
            raise AccessError(_("You do not have permission to modify Stock Warehouses !"))
        return super().write(vals)


class StockLocation(models.Model):
    _inherit = "stock.location"

    @api.model_create_multi
    def create(self, vals_list):
        # if self.env.user.has_group('sales_delivery_report.grp_cap_wh_location_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_wh_location_create_edit'):
        user = self.env.context.get('uid') and self.env['res.users'].browse(self.env.context['uid'])
        if user and not user.has_group('sales_delivery_report.grp_cap_wh_location_create_edit'):
            raise AccessError(_("You do not have permission to create Stock Locations !"))
        return super().create(vals_list)

    def write(self, vals):
        user = self.env.context.get('uid') and self.env['res.users'].browse(self.env.context['uid'])
        if user and user.has_group('sales_delivery_report.grp_cap_wh_location_read') and user.has_group('sales_delivery_report.grp_cap_wh_location_create_edit'):
            raise AccessError(_("You do not have permission to modify Stock Locations."))
        return super().write(vals)

class StockPickingInherit(models.Model):
    _inherit = "stock.picking"

    @api.model_create_multi
    def create(self, vals_list):
        # if self.env.user.has_group('sales_delivery_report.grp_cap_internal_transfer_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_internal_transfer_manage'):
        user = self.env.context.get('uid') and self.env['res.users'].browse(self.env.context['uid'])
        if user and not user.has_group('sales_delivery_report.grp_cap_internal_transfer_manage'):
            raise AccessError(_("You do not have permission to create Stock Transfer !"))
            raise AccessError(_("You do not have permission to create Stock Transfer !"))
        return super(StockPickingInherit, self).create(vals_list)


    def write(self, values):
        # if self.env.user.has_group('sales_delivery_report.grp_cap_internal_transfer_read') and not self.env.user.has_group('sales_delivery_report.grp_cap_internal_transfer_manage'):
        user = self.env.context.get('uid') and self.env['res.users'].browse(self.env.context['uid'])
        if user and  not user.has_group('sales_delivery_report.grp_cap_internal_transfer_manage'):
            raise AccessError(_("You do not have permission to modify Stock Transfer !"))
        return super(StockPickingInherit, self).write(values)

    def unlink(self):
        res = super(StockPickingInherit, self).unlink()
        if not self.env.is_superuser():
            user = self.env.context.get('uid') and self.env['res.users'].browse(self.env.context['uid'])
            if user and not user.has_group('sales_delivery_report.grp_cap_internal_transfer_delete'):
                raise UserError(_("Oh! You don't have the access right to Delete the Transfer!\n Please Contact with the Administrator."))
        return res
