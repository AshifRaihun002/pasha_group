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
            if not list_view or not options or not options.get('action_id'):
                return result

            excluded_action_ids = [
                self.env.ref('misl_requisition.action_requisition_master_type').id,
                self.env.ref('misl_requisition.action_general_requisition_master_type').id,
            ]

            # Skip if current action is excluded
            if options['action_id'] in excluded_action_ids:
                return result

            toolbar = list_view.get('toolbar')
            if not toolbar or not toolbar.get('action'):
                return result  # Nothing to modify

            new_actions = []
            excluded_action_id = self.sudo().env.ref(
                'misl_requisition.requisition_INV_action'
            ).id

            for action in toolbar.get('action', []):
                if action['id'] != excluded_action_id:
                    new_actions.append(action)

            toolbar['action'] = new_actions
            list_view['toolbar'] = toolbar

        except Exception as e:
            # Avoid breaking view loading
            _logger.warning("Error modifying requisition.master get_views: %s", e)

        return result
