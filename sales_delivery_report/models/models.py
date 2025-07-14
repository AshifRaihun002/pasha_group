# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class sales_delivery_report(models.Model):
#     _name = 'sales_delivery_report.sales_delivery_report'
#     _description = 'sales_delivery_report.sales_delivery_report'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

