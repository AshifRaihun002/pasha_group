from datetime import datetime

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class TenderFloating(models.Model):
    _name = 'tender.floating'
    _description = 'Tender Floating Information'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tender Name', default="New", tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    requested_by = fields.Many2one(
        'res.users',
        string='Requested By',
        default=lambda self: self.env.user,
        tracking=True
    )
    pe_name = fields.Char(string='PE Name', required=True, tracking=True)
    bid_package_no = fields.Char(string='BID Package/Lot No/Sub package No/e-GP ID', tracking=True)
    vendor_id = fields.Many2one('res.partner', string='Client', required=True, domain=[('is_company', '=', True)],
                                tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', tracking=True)
    submission_datetime = fields.Datetime(string='Submission Date & Time', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('published', 'Confirmed'),
        ('cancel', 'Cancel')
    ], default='draft', tracking=True)
    purchase_count = fields.Integer(compute='_compute_purchase_count', string='Purchase Count')
    tender_line_ids = fields.One2many('tender.floating.line', 'tender_id', string='Tender Lines')
    tender_price = fields.Float(string='Tender Price', tracking=True)

    def generate_po(self):
        """Generate PO Wizard action"""
        tender_product_id = self.env.company.tender_product_id
        if not tender_product_id:
            raise ValidationError(_("Please set the tender product in the company settings."))
        po_line = []
        po_line.extend([(0, 0, {
            'tender_id': self.id,
            'product_id': tender_product_id.product_variant_id.id,
            'product_qty': 1,
        })])

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate PO'),
            'res_model': 'purchase.order',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_tender_ids': self.ids,
                "default_order_line": po_line,
            }
        }

    def action_view_purchase_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Order'),
            'res_model': 'purchase.order',
            'view_mode': 'list,form',
            'domain': [('tender_ids', 'in', self.ids)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_view_money_requisition(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Money Requisition'),
            'res_model': 'money.requisition',
            'view_mode': 'list,form',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def generate_money_requisition(self):
        """Generate Money requisition action"""
        self.ensure_one()
        tender_product_id = self.env.company.tender_product_id
        if not tender_product_id:
            raise ValidationError(_("Please set the tender product in the company settings."))
        if not self.tender_price:
            raise ValidationError(_("Please set the tender price."))

        money_requisition_model = self.env['money.requisition']

        money_requisition = money_requisition_model.create([{
            'tender_id': self.id,
            'product_service_money_req_ids': [(0, 0, {
                'tender_id': self.id,
                'product_id': tender_product_id.product_variant_id.id,
                'product_qty': 1,
                'product_uom_id': tender_product_id.uom_id.id,
                'price_unit': self.tender_price,
            })],
        }])

        return {
            'type': 'ir.actions.act_window',
            'name': 'Money Requisition',
            'res_model': 'money.requisition',
            'view_mode': 'form',
            'res_id': money_requisition.id,
            'view_id': self.env.ref('misl_money_requisition.money_requisition_master_form').id,
            'domain': [('id', '=', money_requisition.id)],
            'target': 'main',
            'tag': 'reload'
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
                vals['name'] = new_seq
        return super(TenderFloating, self).create(vals_list)

    def _compute_purchase_count(self):
        for tender in self:
            tender.purchase_count = self.env['tender.purchase'].search_count([('tender_id', '=', tender.id)])

    def action_view_purchases(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Tender Purchase'),
            'res_model': 'tender.purchase',
            'view_mode': 'list,form',
            'domain': [('tender_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_create_tender_purchase(self):
        tp_lines = []
        for rec in self:
            tp_lines.extend([
                (0, 0, {
                    'tender_id': rec.id,
                    'product_id': line.product_id.id,
                    'description': line.description,
                    'quantity': line.quantity,
                    'uom_id': line.uom_id.id,
                    'currency_id': line.currency_id.id,
                }) for line in rec.tender_line_ids
            ])

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generate TP'),
            'res_model': 'tender.purchase',
            'target': 'current',
            'view_mode': 'form',
            'context': {
                'default_tender_id': self.id,
                'default_vendor_id': self.vendor_id.id,
                'default_purchase_line_ids': tp_lines,
            }
        }

    def action_publish(self):
        for tender in self:
            if tender.state != 'draft':
                raise ValidationError(_("Only draft tenders can be published."))
            tender.state = 'published'
            tender.message_post(body=_("Tender has been published."))

    def action_cancel(self):
        for tender in self:
            if tender.state not in ['draft', 'published']:
                raise ValidationError(_("Only draft or published tenders can be canceled."))
            tender.state = 'canceled'
            tender.message_post(body=_("Tender has been canceled."))


class TenderFloatingLine(models.Model):
    _name = 'tender.floating.line'
    _description = 'Tender Floating Line'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    tender_id = fields.Many2one('tender.floating', string='Tender', required=True, ondelete='cascade')
    product_id = fields.Many2one(comodel_name='product.product', string='Product', required=True, ondelete='restrict',
                                 tracking=True)
    description = fields.Text(string='Description')
    quantity = fields.Float(string='Quantity', tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id, string='Currency', tracking=True)
    estimated_unit_cost = fields.Float(string='Estimated Unit Cost From APP/DPP/BOM', tracking=True)
    estimated_total_cost = fields.Float(string='Estimated Cost From APP/DPP/BOM', tracking=True)

    actual_est_unit_price = fields.Float(string='Actual Estimated Unit Price', tracking=True)
    actual_est_total_price = fields.Float(string='Actual Estimated Total Price', tracking=True)

    @api.onchange('quantity', 'estimated_unit_cost')
    def _onchange_estimated_total_cost(self):
        for rec in self:
            if rec.quantity and rec.estimated_unit_cost:
                rec.estimated_total_cost = rec.quantity * rec.estimated_unit_cost
            else:
                rec.estimated_total_cost = 0.0

    @api.onchange('quantity', 'actual_est_unit_price')
    def _onchange_actual_est_total_price(self):
        for rec in self:
            if rec.quantity and rec.actual_est_unit_price:
                rec.actual_est_total_price = rec.quantity * rec.actual_est_unit_price
            else:
                rec.actual_est_total_price = 0.0
