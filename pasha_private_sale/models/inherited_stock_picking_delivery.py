from odoo import fields, models, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

class InheritedStockPicking(models.Model):
    _inherit = 'stock.picking'

    # primary inspection page data
    date = fields.Datetime(string='Date', default=lambda self: fields.Datetime.now(),
                           help='Primary Inspection Date')
    name_of_inspector = fields.Char(string="Inspector Name")
    pre_inspector_designation = fields.Char(string="Designation")
    name_of_organization = fields.Char(string="Organization Name")
    description = fields.Char(string="Description")

    attachment_name = fields.Char(string='Attachment Document name')

    _sql_constraints = [
        (
            'attachment_name_uniq', 'unique (attachment_name)', 'The Attachment Document name must be unique !',
         ),
        (
            'secondary_attachment_name_uniq', 'unique (secondary_attachment_name)',
            'The Attachment Document name must be unique !'
        ),
    ]
    attachment_ids = fields.One2many('ir.attachment', 'uploaded_doc_id',
                                     string="Attached documents", copy=True)
    secondary_attachment_ids = fields.One2many('ir.attachment', 'uploaded_secondary_doc_id',
                                     string="Attached Secondary documents", copy=True)
    delivery_status = fields.Selection(
        [
            ('pass', 'Pass'),
            ('fail', 'Fail'),
        ], string='Primary Delivery Status'
    )

    # secondary inspection data:
    secondary_inspection_date = fields.Datetime(string='Secondary Inspection Date', default=lambda self: fields.Datetime.now(),
                                                help='This id for Secondary Inspection Date')
    secondary_inspector_name = fields.Char(string="Secondary Inspector Name")
    secondary_designation = fields.Char(string="Inspector Designation")
    secondary_inspect_organization = fields.Char(string="Secondary Organization Name")
    secondary_inspection_description = fields.Char(string="Secondary Description")

    secondary_attachment_name = fields.Char(string='Secondary Attachment Document name')
    secondary_delivery_status = fields.Selection(
        [
            ('pass', 'Pass'),
            ('fail', 'Fail'),
        ], string='Secondary Delivery Status'
    )

    #For Receiving Reports:
    receiving_report_attach_ids = fields.One2many('ir.attachment', 'receiving_report_doc_id',
                                                  string="Receiving Reports Docs", copy=True)
    receiving_attachment_name = fields.Char(string='Receiving Attachment Document name')
    receiving_date = fields.Date(string='Receiving Date', tracking=True)

    receiving_inspection_line_ids = fields.One2many(
        'stock.picking.receiving.report.line', 'receiving_report_stock_picking_id',
        string="Receiving Inspection Lines"
    )

    can_edit_pre_delivery_inspection = fields.Boolean(
        string='Can Edit Pre Delivery Inspection',
        compute='_compute_can_edit_pre_delivery_inspection',
    )
    can_edit_external_lab_inspection = fields.Boolean(
        string='Can Edit External Lab Inspection',
        compute='_compute_can_edit_external_lab_inspection',
    )
    can_edit_post_landing_inspection = fields.Boolean(
        string='Can Edit Post Landing Inspection',
        compute='_compute_can_edit_post_landing_inspection',
    )
    # can_edit_secondary_inspection = fields.Boolean(
    #     string='Can Edit Secondary Inspection',
    #     compute='_compute_can_edit_secondary_inspection',
    # )

    @api.depends_context('uid')
    def _compute_can_edit_pre_delivery_inspection(self):
        can_edit = self.env.user.has_group('pasha_private_sale.group_pre_delivery_inspection_editor')
        for rec in self:
            rec.can_edit_pre_delivery_inspection = can_edit

    @api.depends_context('uid')
    def _compute_can_edit_external_lab_inspection(self):
        can_edit = self.env.user.has_group('pasha_private_sale.group_external_lab_inspection_editor')
        for rec in self:
            rec.can_edit_external_lab_inspection = can_edit

    @api.depends_context('uid')
    def _compute_can_edit_post_landing_inspection(self):
        can_edit = self.env.user.has_group('pasha_private_sale.group_post_landing_inspection_editor')
        for rec in self:
            rec.can_edit_post_landing_inspection = can_edit

    # @api.depends_context('uid')
    # def _compute_can_edit_secondary_inspection(self):
    #     can_edit = self.env.user.has_group('pasha_private_sale.group_secondary_inspection_editor')
    #     for rec in self:
    #         rec.can_edit_secondary_inspection = can_edit


    def action_upload_file(self):
        attachment_obj = self.env['ir.attachment']
        secondary_attachment_obj = self.env['ir.attachment']
        receiving_attachment_obj = self.env['ir.attachment']

        if self.attachment_ids:
            attachment_obj.create([{
                'name': self.attachment_name or self.name,
                'type': 'binary',
                'datas': self.attachment_ids,
                'res_model': 'stock.picking',
                'res_id': self.id,
            }])

        if self.secondary_attachment_ids:
            secondary_attachment_obj.create([{
                'name': self.secondary_attachment_name or self.name,
                'type': 'binary',
                'datas': self.secondary_attachment_ids,
                'res_model': 'stock.picking',
                'res_id': self.id,
            }])

        if self.receiving_report_attach_ids:
            receiving_attachment_obj.create([{
                'name': self.receiving_attachment_name or self.name,
                'type': 'binary',
                'datas': self.receiving_report_attach_ids,
                'res_model': 'stock.picking',
                'res_id': self.id,
            }])

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    uploaded_doc_id = fields.Many2one('stock.picking', string='Attaches')
    uploaded_secondary_doc_id = fields.Many2one('stock.picking', string='Secondary Attaches')
    receiving_report_doc_id = fields.Many2one('stock.picking', string='Receiving Attaches')

class ReceivingReportStockPickingLine(models.Model):
    _name = 'stock.picking.receiving.report.line'
    _description = 'Receiving Report Inspection Line'

    receiving_report_stock_picking_id = fields.Many2one('stock.picking', string="Sale Orders", ondelete='cascade')
    product_id = fields.Many2one('product.product', string="Product", required=True)
    quantity = fields.Float(string="Received Quantity")
    uom_id = fields.Many2one('uom.uom', string="Unit of Measure")
    receiving_notes = fields.Char(string='Receiving Notes')

