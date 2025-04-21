# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class misl_money_requisition(models.Model):
#     _name = 'misl_money_requisition.misl_money_requisition'
#     _description = 'misl_money_requisition.misl_money_requisition'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

