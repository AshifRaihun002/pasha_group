# -*- coding: utf-8 -*-

# from odoo import models, fields, api


# class pasha_qc_repair(models.Model):
#     _name = 'pasha_qc_repair.pasha_qc_repair'
#     _description = 'pasha_qc_repair.pasha_qc_repair'

#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100

