from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class TenderPreparation(models.Model):
    _name = 'tender.preparation'
    _description = 'Tender Preparation'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Basic Information
    name = fields.Char(string='Reference', default=lambda self: _('New'))
    tender_id = fields.Many2one('tender.floating', string='Related Tender', required=True)
    tender_purchase_id = fields.Many2one('tender.purchase', required=True)
    tender_selection_id = fields.Many2one('tender.selection', required=True)
    preparation_date = fields.Date(string='Preparation Date', default=fields.Date.today)
    responsible_id = fields.Many2one('res.users', string='Responsible', default=lambda self: self.env.user)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('technical', 'Technical Preparation'),
        ('commercial', 'Commercial Preparation'),
        ('ready', 'Ready for Submission'),
        ('submitted', 'Submitted')],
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
    technical_notes = fields.Text(string='Technical Inputs')

    # Technical Document Fields (All in one model)
    trade_license = fields.Binary(string='Trade License')
    trade_license_filename = fields.Char()
    trade_license_expiry = fields.Date(string='Trade License Expiry Date')

    cv_document = fields.Binary(string='CV')
    cv_filename = fields.Char()

    tin_certificate = fields.Binary(string='TIN Certificate')
    tin_filename = fields.Char()
    tin_number = fields.Char(string='TIN Number')

    vat_certificate = fields.Binary(string='VAT Certificate')
    vat_filename = fields.Char()
    vat_number = fields.Char(string='VAT Number')

    tax_clearance = fields.Binary(string='Tax Clearance Certificate')
    tax_clearance_filename = fields.Char()
    tax_clearance_expiry = fields.Date(string='Tax Clearance Expiry Date')

    audit_report = fields.Binary(string='Audit Report')
    audit_report_filename = fields.Char()
    audit_year = fields.Char(string='Audit Year')

    bank_solvency = fields.Binary(string='Bank Solvency Certificate')
    bank_solvency_filename = fields.Char()
    bank_solvency_expiry = fields.Date(string='Bank Solvency Expiry Date')

    warranty_certificate = fields.Binary(string='Warranty Certificate')
    warranty_filename = fields.Char()
    warranty_period = fields.Integer(string='Warranty Period (Months)')

    origin_certificate = fields.Binary(string='Certificate of Origin')
    origin_filename = fields.Char()

    manufacturer_auth = fields.Binary(string='Manufacturer Authorization Letter')
    manufacturer_auth_filename = fields.Char()
    manufacturer_name = fields.Char(string='Manufacturer Name')

    legal_capacity = fields.Binary(string='Declaration of Legal Capacity')
    legal_capacity_filename = fields.Char()

    jv_agreement = fields.Binary(string='JV Agreement')
    jv_agreement_filename = fields.Char()
    jv_partners = fields.Text(string='JV Partners Info')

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
    commercial_notes = fields.Text(string='Commercial Notes')
    attachment = fields.Binary(string='Commercial Documents', required=True)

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

    def action_preview_documents(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/tender/preview/%s' % self.id,
            'target': 'new',
        }

    @api.model_create_multi
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('tender.preparation') or _('New')
        return super(TenderPreparation, self).create(vals)

