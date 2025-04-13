# -*- coding: utf-8 -*-
from odoo import fields, models,api, _
import datetime
import itertools
import logging
import re
from dateutil.relativedelta import relativedelta

class Lead(models.Model):
    _inherit = 'crm.lead'
    estimated_man_cost = fields.Float('Estimated Manpower Cost(TK)')
    raw_material_cost = fields.Float('Raw Material Cost(TK)')
    overhead_cost = fields.Float('Overhead Cost(Tk)')
    delivery_cost = fields.Float('Delivery Cost(Tk)')

    financial_cost = fields.Float('Financial Cost(Tk)')
    delivery_time = fields.Datetime('Delivery Time')
    delivery_system = fields.Char('Delivery System')
    legal_documents = fields.Binary('Legal Documents')
    technical_specify= fields.Char('Technical Specification System')

