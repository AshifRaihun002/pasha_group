from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class TenderPreparation(models.Model):
    _name = 'tender.preparation'
    _description = 'Tender Preparation'
    _order = 'id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Basic Information
    name = fields.Char(string='Reference', copy=False, default='New')
    tender_id = fields.Many2one('tender.floating', string='Tender', required=True, tracking=True)
    package_no = fields.Char(string='Package No.', related='tender_id.bid_package_no', store=True, tracking=True)
    pe_name = fields.Char(string='PE Name', related='tender_id.pe_name', store=True, tracking=True)
    pe_id = fields.Many2one('procuring.entity', related='tender_id.pe_id', store=True, string='Procuring Entity', tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', related='tender_id.source_of_fund', store=True, tracking=True)
    pe_org_name = fields.Char(string='PE Organization Name', related='tender_id.client_id.name', store=True, tracking=True)
    preparation_date = fields.Date(string='Preparation Date', default=fields.Date.today, tracking=True)
    responsible_id = fields.Many2one('res.users', string='Responsible', default=lambda self: self.env.user, tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirm'),],
        default='draft',
        tracking=True
    )
    company_id = fields.Many2one(
        'res.company', string='Company',
        default=lambda self: self.env.company,
        tracking=True
    )
    requested_by = fields.Many2one(
        'res.users',
        string='Requested By',
        default=lambda self: self.env.user,
        tracking=True
    )

    # Technical Documents Section
    technical_notes = fields.Text(string='Technical Inputs', tracking=True)

    # Technical Document Fields (All in one model)
    trade_license = fields.Binary(string='Trade License')
    trade_license_filename = fields.Char('Trade License Filename', tracking=True)
    trade_license_expiry = fields.Date(string='Trade License Expiry Date', tracking=True)

    cv_document = fields.Binary(string='CV')
    cv_filename = fields.Char()

    tin_certificate = fields.Binary(string='TIN Certificate')
    tin_filename = fields.Char()
    tin_number = fields.Char(string='TIN Number', tracking=True)

    vat_certificate = fields.Binary(string='VAT Certificate')
    vat_filename = fields.Char()
    vat_number = fields.Char(string='VAT Number', tracking=True)

    tax_clearance = fields.Binary(string='Tax Clearance Certificate')
    tax_clearance_filename = fields.Char()
    tax_clearance_expiry = fields.Date(string='Tax Clearance Expiry Date', tracking=True)

    audit_report = fields.Binary(string='Audit Report')
    audit_report_filename = fields.Char()
    audit_year = fields.Char(string='Audit Year', tracking=True)

    bank_solvency = fields.Binary(string='Bank Solvency Certificate')
    bank_solvency_filename = fields.Char()
    bank_solvency_expiry = fields.Date(string='Bank Solvency Expiry Date', tracking=True)

    warranty_certificate = fields.Binary(string='Warranty Certificate')
    warranty_filename = fields.Char()
    warranty_period = fields.Integer(string='Warranty Period (Months)', tracking=True)

    origin_certificate = fields.Binary(string='Certificate of Origin')
    origin_filename = fields.Char()

    manufacturer_auth = fields.Binary(string='Manufacturer Authorization Letter')
    manufacturer_auth_filename = fields.Char()
    manufacturer_name = fields.Char(string='Manufacturer Name', tracking=True)

    legal_capacity = fields.Binary(string='Declaration of Legal Capacity')
    legal_capacity_filename = fields.Char()

    jv_agreement = fields.Binary(string='JV Agreement')
    jv_agreement_filename = fields.Char()
    jv_partners = fields.Text(string='JV Partners Info', tracking=True)

    incorporation_cert = fields.Binary(string='Certificate of Incorporation')
    incorporation_filename = fields.Char()

    other_certifications = fields.Binary(string='Other Certifications')
    other_certifications_filename = fields.Char()

    membership_certificate = fields.Binary(string='Membership Certification')
    membership_filename = fields.Char()

    tds_documents = fields.Binary(string='Other TDS Documents')
    tds_filename = fields.Char()

    # Document Status Tracking
    docs_complete = fields.Boolean(string='All Documents Uploaded', compute='_compute_docs_complete')

    # Commercial Preparation Section
    board_meeting_ref_no = fields.Char(string='Board Meeting Reference Number', tracking=True)
    board_meeting_date = fields.Date(string='Board Meeting Date', tracking=True)
    board_meeting_location = fields.Char(string='Board Meeting Location', tracking=True)
    tender_name = fields.Char(string='Tender Name', related='tender_id.tender_name', store=True, tracking=True)
    authorized_person_name = fields.Char(string='Authorized Person Name', tracking=True)
    commercial_notes = fields.Text(string='Commercial Notes', tracking=True)
    attachment = fields.Binary(string='Commercial Documents')

    def action_view_tender(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'tender.floating',
            'view_mode': 'form',
            'res_id': self.tender_id.id,
            'target': 'current',
            'context': {'create': False, 'delete': False},
        }

    def action_complete(self):
        for rec in self:
            if rec.state == 'draft':
                rec.tender_id.preparation_status = 'prepared'
                rec.state = 'confirm'

    @api.depends('trade_license', 'tin_certificate', 'tax_clearance', 'bank_solvency')  # Add all required fields
    def _compute_docs_complete(self):
        for rec in self:
            required_docs = [
                rec.trade_license,
                rec.tin_certificate,
                rec.tax_clearance,
                rec.bank_solvency,
                # Add other mandatory documents
            ]
            rec.docs_complete = all(required_docs)

    def action_start_technical(self):
        self.write({'state': 'technical'})
        self.message_post(body=_("Technical preparation started"))

    def action_complete_technical(self):
        if not self.docs_complete:
            raise ValidationError(_("Please upload all required technical documents"))
        self.write({'state': 'commercial'})
        self.message_post(body=_("Technical preparation completed"))


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('tender.preparation') or _('New')
        return super(TenderPreparation, self).create(vals_list)
