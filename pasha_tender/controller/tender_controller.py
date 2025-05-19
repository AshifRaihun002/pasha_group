from odoo import http
from odoo.http import request


class TenderController(http.Controller):

    @http.route('/tender/preview/<int:prep_id>', type='http', auth="user")
    def tender_preview(self, prep_id, **kwargs):
        preparation = request.env['tender.preparation'].browse(prep_id)
        if not preparation.exists():
            return request.not_found()

        # Implement your preview logic here
        return request.render('pasha_tender.tender_preview_template', {
            'preparation': preparation,
        })