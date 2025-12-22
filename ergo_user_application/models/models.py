# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class ergo_user_application(models.Model):
#     _name = 'ergo_user_application.ergo_user_application'
#     _description = 'ergo_user_application.ergo_user_application'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100
