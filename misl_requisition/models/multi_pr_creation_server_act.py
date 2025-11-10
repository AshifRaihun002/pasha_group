from odoo import models, api, _
import logging

_logger = logging.getLogger(__name__)

class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    @api.model
    def get_views(self, views, options=None):
        result = super().get_views(views, options)

        try:
            # Ensure base structure exists
            list_view = result.get('views', {}).get('list')
            if not list_view:
                return result  # No list view -> nothing to modify

            # Check that options and action_id exist
            if not options or not options.get('action_id'):
                return result

            # Skip specific actions
            excluded_action_ids = [
                self.env.ref('misl_requisition.action_requisition_master_type').id,
                self.env.ref('misl_requisition.action_general_requisition_master_type').id,
            ]

            if options['action_id'] not in excluded_action_ids:
                toolbar = list_view.get('toolbar', {})
                actions = toolbar.get('action', [])

                if actions:
                    # Filter out the unwanted action
                    excluded_action_id = self.sudo().env.ref(
                        'misl_requisition.requisition_PR_action'
                    ).id
                    filtered_actions = [
                        act for act in actions if act['id'] != excluded_action_id
                    ]
                    toolbar['action'] = filtered_actions
                    list_view['toolbar'] = toolbar

        except Exception as e:
            # Avoid breaking Odoo UI; just log the issue
            _logger.warning("Error adjusting toolbar actions in get_views: %s", e)

        return result
