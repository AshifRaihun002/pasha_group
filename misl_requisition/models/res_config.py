
# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    module_misl_requisition_sale_order = fields.Boolean("Create Requisition from Sales Order")
    module_misl_requisition_mo = fields.Boolean("Use Requisition for Manufacturing Order")
    module_misl_requisition_bill = fields.Boolean("Use Requisition for Vendor Bill Register Payment")
    
    

    # Module installation from settings(for MISL/MAH purposes)
    install_misl_money_requisition = fields.Boolean(
        string="Enable Misl Money Requisition",
        config_parameter="misl_money_requisition.install"
    )

    @api.model
    def get_values(self):
        res = super().get_values()
        module_installed = self.env['ir.module.module'].sudo().search([
            ('name', '=', 'misl_money_requisition'),
            ('state', 'in', ['installed', 'to upgrade'])
        ])
        res.update({
            'install_misl_money_requisition': bool(module_installed),
        })
        return res

    def set_values(self):
        super().set_values()
        module_obj = self.env['ir.module.module'].sudo()
        module = module_obj.search([('name', '=', 'misl_money_requisition')])

        if self.install_misl_money_requisition:
            if module and module.state != 'installed':
                module.button_install()
        else:
            if module and module.state == 'installed':
                module.button_uninstall()

