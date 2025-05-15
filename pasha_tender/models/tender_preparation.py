from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class TenderPreparation(models.Model):
    _name = 'tender.preparation'
    _description = 'Tender Preparation'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Basic Fields
    name = fields.Char(string='Reference', default=lambda self: _('New'), readonly=True)
    tender_id = fields.Many2one(
        'tender.floating',
        string='Related Tender',
        required=True,
        domain="[('state', '=', 'selection')]"
    )
    preparation_date = fields.Date(string='Preparation Date', default=fields.Date.today)
    responsible_id = fields.Many2one(
        'res.users',
        string='Responsible',
        default=lambda self: self.env.user
    )
    state = fields.Selection([
        ('draft', 'Draft'),
        ('technical', 'Technical Preparation'),
        ('commercial', 'Commercial Preparation'),
        ('ready', 'Ready for Submission'),
        ('submitted', 'Submitted')],
        default='draft',
        tracking=True
    )

    # Technical Documents Section
    technical_document_ids = fields.One2many(
        'tender.technical.document',
        'preparation_id',
        string='Technical Documents'
    )
    technical_notes = fields.Text(string='Technical Notes')

    # Commercial Documents Section
    commercial_document_ids = fields.One2many(
        'tender.commercial.document',
        'preparation_id',
        string='Commercial Documents'
    )
    commercial_notes = fields.Text(string='Commercial Notes')

    # Submission Fields
    submission_method = fields.Selection([
        ('manual', 'Manual Submission'),
        ('email', 'Email Submission')],
        string='Submission Method'
    )
    submission_date = fields.Datetime(string='Actual Submission Date')
    submission_confirmation = fields.Binary(string='Submission Proof')
    submission_notes = fields.Text(string='Submission Notes')

    # Constraints
    _sql_constraints = [
        ('tender_uniq', 'unique(tender_id)', 'Preparation already exists for this tender!'),
    ]

    # Sequence Generation
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                requested_date = datetime.today().date()
                vals['name'] = self.env['ir.sequence'].next_by_code(self._name, requested_date) or _('/')
            return super(TenderPreparation, self).create(vals_list)

    # Workflow Methods
    def action_start_technical(self):
        self.write({'state': 'technical'})
        self.message_post(body=_("Technical preparation started"))

    def action_complete_technical(self):
        if not self.technical_document_ids:
            raise ValidationError(_("Please upload at least one technical document"))
        self.write({'state': 'commercial'})
        self.message_post(body=_("Technical preparation completed"))

    def action_complete_commercial(self):
        if not self.commercial_document_ids:
            raise ValidationError(_("Please upload at least one commercial document"))
        self.write({'state': 'ready'})
        self.message_post(body=_("Commercial preparation completed"))

    def action_preview_documents(self):
        # Implement document preview logic
        return {
            'type': 'ir.actions.act_url',
            'url': '/tender/preview/%s' % self.id,
            'target': 'new',
        }

    def action_send_submission_reminder(self):
        # Implement reminder logic
        template = self.env.ref('your_module.email_template_tender_submission_reminder')
        template.send_mail(self.id, force_send=True)
        self.message_post(body=_("Submission reminder sent to team"))

    def action_submit_tender(self):
        self.ensure_one()
        if self.state != 'ready':
            raise ValidationError(_("Tender must be in 'Ready' state before submission"))

        self.write({
            'state': 'submitted',
            'submission_date': fields.Datetime.now()
        })

        # Link to tender floating
        self.tender_id.write({'state': 'submitted'})

        # Send submission confirmation
        if self.submission_method == 'email':
            template = self.env.ref('your_module.email_template_tender_submission')
            template.send_mail(self.id, force_send=True)

        self.message_post(body=_("Tender successfully submitted"))
        return True


class TenderTechnicalDocument(models.Model):
    _name = 'tender.technical.document'
    _description = 'Technical Document'

    preparation_id = fields.Many2one('tender.preparation', required=True)
    document_type = fields.Selection([
        ('trade_license', 'Trade License'),
        ('cv', 'CV'),
        ('tin', 'TIN'),
        ('vat', 'VAT'),
        ('tax_clearance', 'Tax Clearance Certificate'),
        ('audit', 'Audit Report'),
        ('solvency', 'Bank Solvency Certificate'),
        ('warranty', 'Warranty Certificate'),
        ('origin', 'Certificate of Origin'),
        ('authorization', 'Manufacturer Authorization Letter'),
        ('legal_capacity', 'Declaration of legal capacity'),
        ('jv_agreement', 'JV agreement'),
        ('incorporation', 'Certificate of incorporation'),
        ('certifications', 'Certifications'),
        ('membership', 'Membership certification'),
        ('other', 'Other documents relevant to TDS')],
        string='Document Type',
        required=True
    )
    attachment_id = fields.Many2one(
        'ir.attachment',
        string='Attachment',
        required=True,
        domain="[('res_model', '=', 'tender.preparation'), ('res_id', '=', preparation_id)]"
    )
    description = fields.Text(string='Description')
    expiry_date = fields.Date(string='Expiry Date')
    is_valid = fields.Boolean(string='Is Valid', compute='_compute_is_valid', store=True)

    @api.depends('expiry_date')
    def _compute_is_valid(self):
        today = fields.Date.today()
        for doc in self:
            doc.is_valid = not doc.expiry_date or doc.expiry_date >= today


class TenderCommercialDocument(models.Model):
    _name = 'tender.commercial.document'
    _description = 'Commercial Document'
    _inherit = ['mail.thread']

    preparation_id = fields.Many2one('tender.preparation', required=True)
    name = fields.Char(string='Document Name', required=True)
    attachment_id = fields.Many2one(
        'ir.attachment',
        string='Attachment',
        required=True,
        domain="[('res_model', '=', 'tender.preparation'), ('res_id', '=', preparation_id)]"
    )
    confidential = fields.Boolean(string='Confidential')
    description = fields.Text(string='Description')
    download_count = fields.Integer(string='Download Count', default=0)

    def action_download(self):
        self.download_count += 1
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % self.attachment_id.id,
            'target': 'self',
        }