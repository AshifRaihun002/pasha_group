# -*- coding: utf-8 -*-
# from odoo import http


# class HrMealManagement(http.Controller):
#     @http.route('/hr_meal_management/hr_meal_management', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/hr_meal_management/hr_meal_management/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('hr_meal_management.listing', {
#             'root': '/hr_meal_management/hr_meal_management',
#             'objects': http.request.env['hr_meal_management.hr_meal_management'].search([]),
#         })

#     @http.route('/hr_meal_management/hr_meal_management/objects/<model("hr_meal_management.hr_meal_management"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('hr_meal_management.object', {
#             'object': obj
#         })

