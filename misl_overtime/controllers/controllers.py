# -*- coding: utf-8 -*-
# from odoo import http


# class /opt/projects/mirDevelopment/misl-products/mislOvertime(http.Controller):
#     @http.route('//opt/projects/mir_development/misl-products/misl_overtime//opt/projects/mir_development/misl-products/misl_overtime', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('//opt/projects/mir_development/misl-products/misl_overtime//opt/projects/mir_development/misl-products/misl_overtime/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('/opt/projects/mir_development/misl-products/misl_overtime.listing', {
#             'root': '//opt/projects/mir_development/misl-products/misl_overtime//opt/projects/mir_development/misl-products/misl_overtime',
#             'objects': http.request.env['/opt/projects/mir_development/misl-products/misl_overtime./opt/projects/mir_development/misl-products/misl_overtime'].search([]),
#         })

#     @http.route('//opt/projects/mir_development/misl-products/misl_overtime//opt/projects/mir_development/misl-products/misl_overtime/objects/<model("/opt/projects/mir_development/misl-products/misl_overtime./opt/projects/mir_development/misl-products/misl_overtime"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('/opt/projects/mir_development/misl-products/misl_overtime.object', {
#             'object': obj
#         })
