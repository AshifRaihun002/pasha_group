from odoo import models, api, _
import logging

_logger = logging.getLogger(__name__)

class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    @api.model
    def get_views(self, views, options=None):
        result = super().get_views(views, options)

        try:
            list_view = result.get('views', {}).get('list')
            if not list_view:
                return result  # No list view → nothing to modify

            # Guard against missing options or action_id
            if not options or not options.get('action_id'):
                return result

            excluded_action_id = self.env.ref(
                'misl_requisition.action_requisition_purchase_list_menu_action'
            ).id

            # Skip modification for that specific menu action
            if options['action_id'] == excluded_action_id:
                return result

            # Toolbar might not exist — check before accessing
            toolbar = list_view.get('toolbar')
            if not toolbar:
                return result

            actions = toolbar.get('action', [])
            if not actions:
                return result

            # Filter unwanted action
            unwanted_action_id = self.sudo().env.ref(
                'misl_rfq.requisition_generate_po_action'
            ).id
            new_actions = [a for a in actions if a['id'] != unwanted_action_id]

            # Update safely
            toolbar['action'] = new_actions
            list_view['toolbar'] = toolbar

        except Exception as e:
            _logger.warning("Error in requisition.master get_views: %s", e)

        return result
