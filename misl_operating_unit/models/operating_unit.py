# -*- coding: utf-8 -*-
import base64
import io
import os
from random import randrange

from odoo import Command, _, api, fields, models, tools
from odoo.exceptions import UserError, ValidationError
from odoo.modules.module import get_resource_path
from odoo.tools import file_open
from PIL import Image


class OperatingUnit(models.Model):
    _name = "operating.unit"
    _description = "Operating Units"
    _order = "sequence, name"
    name = fields.Char(required=True, string='Operating Unite')
    type = fields.Selection(
        [("branch", "Branch"), ("project", "Project"), ('lpc', 'LPC')],
        default="branch",
        required=True,
        string="Type",
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        index=True,
        required=True,
        default=lambda s: s.env.company,
    )
    parent_id = fields.Many2one("operating.unit", string="Parent Operating Unit")
    joint_ventures_ids = fields.Many2many("res.company", string="Joint Ventures")

    @api.onchange("company_id")
    def _validate_parent_id(self):
        self.parent_id = (
            self.parent_id if self.company_id == self.parent_id.company_id else None
        )

    def copy(self, default=None):
        raise UserError(
            _(
                "Duplicating a operating unit is not allowed. \
                Please create a new operating unit instead."
            )
        )

    def _get_logo(self):
        with file_open('base/static/img/res_company_logo.png', 'rb') as file:
            return base64.b64encode(file.read())

    def _default_currency_id(self):
        return self.env.user.company_id.currency_id

    def _get_default_favicon(self, original=False):
        img_path = get_resource_path("web", "static/img/favicon.ico")
        with tools.file_open(img_path, "rb") as f:
            if original:
                return base64.b64encode(f.read())
            color = (
                randrange(32, 224, 24),
                randrange(32, 224, 24),
                randrange(32, 224, 24),
            )
            original = Image.open(f)
            new_image = Image.new("RGBA", original.size)
            height = original.size[1]
            width = original.size[0]
            bar_size = 1
            for y in range(height):
                for x in range(width):
                    pixel = original.getpixel((x, y))
                    if height - bar_size <= y + 1 <= height:
                        new_image.putpixel((x, y), (color[0], color[1], color[2], 255))
                    else:
                        new_image.putpixel(
                            (x, y), (pixel[0], pixel[1], pixel[2], pixel[3])
                        )
            stream = io.BytesIO()
            new_image.save(stream, format="ICO")
            return base64.b64encode(stream.getvalue())

    # name = fields.Char(
    #     related="partner_id.name",
    #     string="Name",
    #     required=True,
    #     store=True,
    #     readonly=False,
    # )
    sequence = fields.Integer(help="Used to order Operating Units", default=10)
    child_ids = fields.One2many(
        "operating.unit", "parent_id", string="Childs", store=True
    )
    partner_id = fields.Many2one("res.partner", string="Partner", required=True)
    report_header = fields.Html(
        string="Operating Unit Tagline",
        help="Appears by default on the top right corner \
                of your printed documents (report header).",
    )
    report_footer = fields.Html(
        string="Report Footer",
        translate=True,
        help="Footer text displayed at the bottom of all reports.",
    )
    operating_unit_details = fields.Html(
        string="Operating Unit Details",
        help="Header text displayed at the top of all reports.",
    )
    logo = fields.Binary(
        default=_get_logo,
        string="Operating Unit Logo",
        attachment=True
    )
    logo_web = fields.Binary(compute="_compute_logo_web", store=True, attachment=False)
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self._default_currency_id(),
    )
    user_ids = fields.Many2many(
        "res.users",
        "operating_unit_users_rel",
        "cid",
        "user_id",
        string="Accepted Users",
    )
    street = fields.Char(compute="_compute_address", inverse="_inverse_street")
    street2 = fields.Char(compute="_compute_address", inverse="_inverse_street2")
    zip = fields.Char(compute="_compute_address", inverse="_inverse_zip")
    city = fields.Char(compute="_compute_address", inverse="_inverse_city")
    state_id = fields.Many2one(
        "res.country.state",
        compute="_compute_address",
        inverse="_inverse_state",
        string="Fed. State",
        domain="[('country_id', '=?', country_id)]",
    )
    bank_ids = fields.One2many(related="partner_id.bank_ids", readonly=False)
    country_id = fields.Many2one(
        "res.country",
        compute="_compute_address",
        inverse="_inverse_country",
        string="Country",
    )
    email = fields.Char(related="partner_id.email", store=True, readonly=False)
    phone = fields.Char(related="partner_id.phone", store=True, readonly=False)
    mobile = fields.Char(related="partner_id.mobile", store=True, readonly=False)
    website = fields.Char(related="partner_id.website", readonly=False)
    vat = fields.Char(related="partner_id.vat", string="Tax ID", readonly=False)
    company_registry = fields.Char(
        compute="_compute_company_registry",
        store=True,
        readonly=False,
        string="Registry",
    )
    paperformat_id = fields.Many2one(
        "report.paperformat",
        "Paper format",
        default=lambda self: self.env.ref(
            "base.paperformat_euro", raise_if_not_found=False
        ),
    )
    external_report_layout_id = fields.Many2one("ir.ui.view", "Document Template")
    base_onboarding_company_state = fields.Selection(
        [("not_done", "Not done"), ("just_done", "Just done"), ("done", "Done")],
        string="State of the onboarding company step",
        default="not_done",
    )
    favicon = fields.Binary(
        string="Favicon",
        help="This field holds the image used to display a favicon for a given Operating Unit.",
        default=_get_default_favicon,
    )
    font = fields.Selection(
        [
            ("Lato", "Lato"),
            ("Roboto", "Roboto"),
            ("Open_Sans", "Open Sans"),
            ("Montserrat", "Montserrat"),
            ("Oswald", "Oswald"),
            ("Raleway", "Raleway"),
        ],
        default="Lato",
    )
    primary_color = fields.Char()
    secondary_color = fields.Char()
    layout_background = fields.Selection(
        [("Blank", "Blank"), ("Geometric", "Geometric"), ("Custom", "Custom")],
        default="Blank",
        required=True,
    )
    layout_background_image = fields.Binary("Background Image")
    _sql_constraints = [
        ("name_uniq", "unique (name)", "The Operating Unit name must be unique !")
    ]

    def init(self):
        for company in self.search([("paperformat_id", "=", False)]):
            paperformat_euro = self.env.ref("base.paperformat_euro", False)
            if paperformat_euro:
                company.write({"paperformat_id": paperformat_euro.id})
        sup = super(OperatingUnit, self)
        if hasattr(sup, "init"):
            sup.init()

    def _get_company_address_field_names(self):
        """Return a list of fields coming from the address partner to match
        on company address fields. Fields are labeled same on both models."""
        return ["street", "street2", "city", "zip", "state_id", "country_id"]

    def _get_company_address_update(self, partner):
        return {
            fname: partner[fname] for fname in self._get_company_address_field_names()
        }

    def _compute_company_registry(self):
        for company in self:
            company.company_registry = company.company_registry

    def _compute_address(self):
        for company in self.filtered(lambda company: company.partner_id):  # noqa
            address_data = company.partner_id.sudo().address_get(adr_pref=["contact"])
            if address_data["contact"]:
                partner = company.partner_id.browse(address_data["contact"]).sudo()
                company.update(company._get_company_address_update(partner))

    def _inverse_street(self):
        for company in self:
            company.partner_id.street = company.street

    def _inverse_street2(self):
        for company in self:
            company.partner_id.street2 = company.street2

    def _inverse_zip(self):
        for company in self:
            company.partner_id.zip = company.zip

    def _inverse_city(self):
        for company in self:
            company.partner_id.city = company.city

    def _inverse_state(self):
        for company in self:
            company.partner_id.state_id = company.state_id

    def _inverse_country(self):
        for company in self:
            company.partner_id.country_id = company.country_id

    @api.depends("partner_id.image_1920")
    def _compute_logo_web(self):
        for company in self:
            company.logo_web = tools.image_process(
                company.partner_id.image_1920, size=(180, 0)
            )

    @api.onchange("state_id")
    def _onchange_state(self):
        if self.state_id.country_id:
            self.country_id = self.state_id.country_id

    @api.onchange("country_id")
    def _onchange_country_id(self):
        if self.country_id:
            self.currency_id = self.country_id.currency_id

    def cache_restart(self):
        self.clear_caches()

    @api.model_create_multi
    def create(self, vals_list):
        created_units = []

        for vals in vals_list:
            if vals.get('type') == 'lpc' and not self.env.context.get('lpc'):
                raise ValidationError(
                    _('You cannot create a LPC Type Operating Unit manually. It will be automatically created when a company is created.')
                )

        for vals in vals_list:
            if not vals.get("name") or vals.get("partner_id"):
                self.clear_caches()
                ou = super(OperatingUnit, self).create(vals)
                created_units.append(ou)
            else:
                partner = self.env["res.partner"].create({
                    "name": vals["name"],
                    "is_company": True,
                    "image_1920": vals.get("logo"),
                    "email": vals.get("email"),
                    "phone": vals.get("phone"),
                    "website": vals.get("website"),
                    "vat": vals.get("vat"),
                    "country_id": vals.get("country_id"),
                })
                vals["partner_id"] = partner.id
                self.clear_caches()
                ou = super(OperatingUnit, self).create(vals)
                self.env.user.write({"operating_unit_ids": [Command.link(ou.id) for ou in created_units]})

                if vals.get("currency_id"):
                    currency = self.env["res.currency"].browse(vals["currency_id"])
                    if not currency.active:
                        currency.write({"active": True})

                created_units.append(ou)

        return sum(created_units, self.browse())

    def write(self, values):
        self.clear_caches()
        if not values.get("logo"):
            values["logo"] = self._get_default_favicon()
        # else:
        #     logo_img = values.get("logo")
        #     with open(logo_img, 'rb') as file:
        #         values["logo"] = base64.b64encode(file.read()).decode()
        # Make sure that the selected currency is enabled
        if values.get("currency_id"):
            currency = self.env["res.currency"].browse(values["currency_id"])
            if not currency.active:
                currency.write({"active": True})

        res = super(OperatingUnit, self).write(values)

        company_address_fields = self._get_company_address_field_names()
        company_address_fields_upd = set(company_address_fields) & set(values.keys())
        if company_address_fields_upd:
            self.invalidate_cache(fnames=company_address_fields)
        return res

    @api.constrains("parent_id")
    def _check_parent_id(self):
        if not self._check_recursion():
            raise ValidationError(_("You cannot create recursive operating unit."))

    @api.model
    def action_open_base_onboarding_company(self):
        """Onboarding step for company basic information."""
        action = self.env["ir.actions.actions"]._for_xml_id(
            "base.action_open_base_onboarding_company"
        )
        action["res_id"] = self.env.company.id
        return action

    def set_onboarding_step_done(self, step_name):
        if self[step_name] == "not_done":
            self[step_name] = "just_done"

    def get_and_update_onbarding_state(self, onboarding_state, steps_states):
        """Needed to display onboarding animations only one time."""
        old_values = {}
        all_done = True
        for step_state in steps_states:
            old_values[step_state] = self[step_state]
            if self[step_state] == "just_done":
                self[step_state] = "done"
            all_done = all_done and self[step_state] == "done"

        if all_done:
            old_values["onboarding_state"] = (
                "just_done" if self[onboarding_state] == "not_done" else "done"
            )
            self[onboarding_state] = "done"
        return old_values

    def action_save_onboarding_company_step(self):
        if bool(self.street):
            self.set_onboarding_step_done("base_onboarding_company_state")

    @api.model
    def _get_main_company(self):
        try:
            main_company = self.sudo().env.ref("base.main_company")
        except ValueError:
            main_company = (
                self.env["res.company"].sudo().search([], limit=1, order="id")
            )
        return main_company

    def name_get(self):
        res = []
        for rec in self:
            p, head = list(), rec
            while head.parent_id:
                head = head.parent_id
                p.append(head.name)
            res.append(
                (
                    rec.id,
                    f'{" / ".join(p[::-1])}{" / " if rec.parent_id else ""}{rec.name}',
                )
            )
        return res
