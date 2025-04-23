# -*- coding: utf-8 -*-
# from odoo import http


# class MislMovement(http.Controller):
#     @http.route('/misl_movement/misl_movement', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/misl_movement/misl_movement/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('misl_movement.listing', {
#             'root': '/misl_movement/misl_movement',
#             'objects': http.request.env['misl_movement.misl_movement'].search([]),
#         })

#     @http.route('/misl_movement/misl_movement/objects/<model("misl_movement.misl_movement"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('misl_movement.object', {
#             'object': obj
#         })
