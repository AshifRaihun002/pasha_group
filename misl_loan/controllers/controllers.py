# -*- coding: utf-8 -*-
# from odoo import http


# class Misl-loan(http.Controller):
#     @http.route('/misl-loan/misl-loan', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/misl-loan/misl-loan/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('misl-loan.listing', {
#             'root': '/misl-loan/misl-loan',
#             'objects': http.request.env['misl-loan.misl-loan'].search([]),
#         })

#     @http.route('/misl-loan/misl-loan/objects/<model("misl-loan.misl-loan"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('misl-loan.object', {
#             'object': obj
#         })
