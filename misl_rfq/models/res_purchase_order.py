from num2words import num2words

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class InheritPurchaseOrder(models.Model):
    _order = 'id desc'
    _inherit = 'purchase.order'

    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'PO Sent'),
        ('to approve', 'To Approve'),
        ('purchase', 'Approved'),
        ('done', 'Locked'),
        ('cancel', 'Cancelled')
    ], string='Status', readonly=True, index=True, copy=False, default='draft', tracking=True)
    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', compute='_compute_approval_config_id', store=True
    )

    def _get_default_approval_stage(self):
        return self.env['approval.line'].search(
            [('config_id.approval_type', '=', 'po'), ('company_id', '=', self.env.company.id)],
            order="sequence asc", limit=1
        ).id

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage",
        domain="[('config_id', '=', approval_config_id), ('company_id', '=', company_id), ('config_id', '!=', False)]",
        default=_get_default_approval_stage,
        copy=False, tracking=True,
    )
    approval_history_line_ids = fields.One2many(
        'po.approval.history', 'po_id', string="Approval History")
    is_user_approver = fields.Boolean(string='Is User Approver', compute='_compute_is_user_approver')
    requisition_master_ids = fields.Many2many(
        'requisition.master', string="Purchase Requisition", store=True
    )
    company_person_id = fields.Many2one(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Company Contract Person'
    )
    company_approver_id = fields.Many2one(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Company Approver Person'
    )
    vendor_contact_person_id = fields.Many2one(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Vendor Contract Person'
    )
    company_responsible_person_ids = fields.Many2many(
        'hr.employee', domain="[('company_id', '=', company_id)]", string='Company Responsible Person (Copy)'
    )
    responsible_person_copy = fields.Html(string='Responsible Person (Copy)')
    ven_contact_person_id = fields.Many2one(
        'res.partner',
        domain="[('parent_id', '=', partner_id)]",
        string='Vendor Contact Person (Attention)'
    )
    email_subject = fields.Char("Email Subject")
    email_top_body = fields.Html("Email Body")
    email_bottom_body = fields.Html("Email Body Bottom Part")
    general_terms = fields.Html("General Terms")
    purchase_payment_type = fields.Selection(
        [
            ('cash_purchase', 'Cash Purchase'),
            ('credit_purchase', 'Credit Purchase'),
            ('local_purchase', 'Local Purchase')
        ], string="Purchase Types", default="cash_purchase"
    )
    terms_and_conditions_id = fields.Many2one('po.terms.condition', string="PO Terms and Conditions")
    terms_and_conditions = fields.Html(string="Terms and Conditions")

    def button_draft(self):
        res = super(InheritPurchaseOrder, self).button_draft()
        first_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', self.approval_config_id.id),
                    ('company_id', '=', self.company_id.id)
                ],
                order='sequence asc', limit=1
            )
        self.write({'state': 'draft', 'stage_id': first_stage.id})
        return res

    @api.onchange('terms_and_conditions_id')
    def onchange_terms_and_conditions_id(self):
        for rec in self:
            rec.terms_and_conditions = rec.terms_and_conditions_id.terms_condition if rec.terms_and_conditions_id else ''
            rec.responsible_person_copy = rec.terms_and_conditions_id.responsible_person_copy if rec.terms_and_conditions_id else ''

    @api.model_create_multi
    def create(self, vals_list):
        res = super(InheritPurchaseOrder, self).create(vals_list)
        for vals in vals_list:
            if not vals.get('order_line'):
                raise ValidationError(_("Please add at least one PO line!"))
        return res

    @api.depends('company_id')
    def _compute_approval_config_id(self):
        for record in self:
            approval = self.env['approval.config'].search(
                [('approval_type', '=', 'po'), ('company_id', '=', record.company_id.id)], limit=1,
            )
            record.approval_config_id = approval.id if approval else False

    @api.onchange('approval_config_id')
    def onchange_approval_config_id(self):
        for rec in self:
            if rec.approval_config_id:
                rec.stage_id = self.env["approval.line"].search([
                    ('config_id', '=', rec.approval_config_id.id)
                ], limit=1).id

    def total_amount_inwords(self):
        self.ensure_one()
        # Convert the number to words using num2words
        amount_in_words = num2words(self.tax_totals.get('total_amount', 0), lang='en_IN')  # Use 'en_IN' for the Indian numbering system
        amount_in_words = amount_in_words.replace(',', '')

        # Customize the output based on your requirements
        if self.currency_id.name == 'BDT':
            amount_in_words = amount_in_words.upper() + ' TAKA ONLY.'
        elif self.currency_id.name == 'USD':
            amount_in_words = 'USD ' + amount_in_words.upper() + ' ONLY.'
        # Add more currencies as needed
        return amount_in_words

    def final_approved(self):
        for rec in self:
            final_approved = rec.approval_history_line_ids.sudo().search(
                [('action_type', '=', 'authorized')], order='id desc', limit=1
            ).user_id.name if rec.state =='done' else False
            return final_approved

    def get_user_department(self):
        for rec in self:
            employee = self.env['hr.employee'].sudo().search([('user_id', '=', rec.user_id.id)], limit=1)

            # Get department
            if not employee.department_id.name:
                return
            return employee.department_id.name

    @api.depends('stage_id.user_ids')
    def _compute_is_user_approver(self):
        for rec in self:
            is_erp_manager = False
            has_approval_access = self.env.user in rec.stage_id.user_ids

            # Check if the current user is in the 'erp_manager' group
            erp_manager_group = self.env.ref('base.group_erp_manager')
            if erp_manager_group and self.env.user in erp_manager_group.users:
                is_erp_manager = True

            rec.is_user_approver = has_approval_access or is_erp_manager

    def send_back_note(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Send Back Note'),
            'res_model': 'sent.back.wizard.po',
            'target': 'new',
            'view_mode': 'form',
            'context': {
                'po_id': self.id,  # Pass the current record ID dynamically
            },
        }

    def approve_po(self):
        for record in self:
            # Validation: Check if there are any product lines in the purchase order
            if not record.order_line:
                raise ValidationError(_("No products added to the Purchase Order. Please add products to proceed."))

            # Validation: Check if the approval config exists
            approval_config = record.approval_config_id

            current_stage_sequence = record.stage_id.sequence

            # Find the next stage based on the current stage's sequence
            next_stage = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('company_id', '=', record.company_id.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',  # Ensure it's ascending to get the immediate next stage
                limit=1
            )

            # Prepare history data
            history_data = {
                'action_type': 'authorized',
                'po_id': record.id,
                'stage_id': record.stage_id.id,
                'user_id': self.env.user.id,
                'date': fields.Datetime.now()
            }

            if next_stage and self.env.user in record.stage_id.user_ids:
                # Move to the next stage and update the state to 'approval_pending'
                record.write({'stage_id': next_stage.id})

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            elif next_stage and self.env.user not in next_stage.user_ids:
                raise UserError(_("You are not allowed to approve this stage."))

            elif record.state in ('draft', 'sent'):
                # Mark the purchase order as approved
                record.button_confirm()
                self.write({'state': 'done', 'priority': '0'})

                # Create the approval history record
                self.env['po.approval.history'].create(history_data)
            else:
                # If no next stage remains, raise an error
                raise ValidationError(_("No Approval Remaining"))


class PurchaseOrderLineExt(models.Model):
    _inherit = 'purchase.order.line'

    cs_id = fields.Many2one('comparative.statement', string="CS")
    rfq_ref_id = fields.Many2one('request.for.quotation', string='RFQ ID', related='cs_id.rfq_id', store=True)
    requisition_id = fields.Many2one('requisition.master')
    requisition_line_id = fields.Many2one('requisition.product.service')
    reason = fields.Char(string="Reason")
