
# -*- coding: utf-8 -*-
from odoo import api, fields, models, SUPERUSER_ID, _
from odoo.exceptions import UserError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    module_misl_stock_operating_unit = fields.Boolean("Use In Inventory", group="base.group_user,base.group_portal")
    sale = fields.Boolean("Use In Sales", group="base.group_user,base.group_portal", config_parameter="misl_operating_unit.sale")
    purchase = fields.Boolean("Use In Purchase", group="base.group_user,base.group_portal", config_parameter="misl_operating_unit.purchase")
    mrp = fields.Boolean("Use In Manufacturing", group="base.group_user,base.group_portal", config_parameter="misl_operating_unit.mrp")
    module_misl_requisition = fields.Boolean("Use In Requisition", group="base.group_user,base.group_portal")
    module_misl_employee_operating_unit = fields.Boolean("Use In Employee", group="base.group_user,base.group_portal")
    
