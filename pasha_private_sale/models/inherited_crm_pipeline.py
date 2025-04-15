# -*- coding: utf-8 -*-
from odoo import fields, models


class Lead(models.Model):
    _inherit = 'crm.lead'

    estimated_manpower_cost = fields.Float('Estimated Manpower Cost(TK)')
    raw_material_cost = fields.Float('Raw Material Cost(TK)')
    overhead_cost = fields.Float('Overhead Cost(Tk)')
    delivery_cost = fields.Float('Delivery Cost(Tk)')

    financial_cost = fields.Float('Financial Cost(Tk)')
    delivery_time = fields.Datetime('Delivery Time')
    delivery_system = fields.Char('Delivery System')
    legal_documents = fields.Binary('Legal Documents')
    technical_specification = fields.Char('Technical Specification System')
