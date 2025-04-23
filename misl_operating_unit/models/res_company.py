from odoo import Command, api, fields, models,tools
import base64
import os
import io
from PIL import Image
from odoo.modules.module import get_resource_path
from random import randrange

class Company(models.Model):
    _inherit = "res.company"

    company_type = fields.Selection(
        [("company", "Company"), ("joint_venture", "Joint Venture")],
        default="company",
        required=True,
        string="Type",
    )

    vat = fields.Char(related="partner_id.vat", string="VAT ID", readonly=False)
    tax = fields.Char(related="partner_id.tax", string="TAX ID", readonly=False)
    operating_unit_ids = fields.Many2many("operating.unit", string="Operating Units")
    joint_venture_ids = fields.Many2many(
        "res.company",
        "joint_venture_company_rel",
        "id",
        "company_id",
        string="Joint Ventures",
        context={"default_company_type": lambda s: s.company_type},
    )
    fax = fields.Char(string='Fax')

    def _get_default_favicon(self, original=False):
        img_path = get_resource_path('web', 'static/img/favicon.ico')
        with tools.file_open(img_path, 'rb') as f:
            if original:
                return base64.b64encode(f.read())
            # Modify the source image to add a colored bar on the bottom
            # This could seem overkill to modify the pixels 1 by 1, but
            # Pillow doesn't provide an easy way to do it, and this
            # is acceptable for a 16x16 image.
            color = (randrange(32, 224, 24), randrange(32, 224, 24), randrange(32, 224, 24))
            original = Image.open(f)
            new_image = Image.new('RGBA', original.size)
            height = original.size[1]
            width = original.size[0]
            bar_size = 1
            for y in range(height):
                for x in range(width):
                    pixel = original.getpixel((x, y))
                    if height - bar_size <= y + 1 <= height:
                        new_image.putpixel((x, y), (color[0], color[1], color[2], 255))
                    else:
                        new_image.putpixel((x, y), (pixel[0], pixel[1], pixel[2], pixel[3]))
            stream = io.BytesIO()
            new_image.save(stream, format="ICO")
            return base64.b64encode(stream.getvalue())

    @api.model_create_multi
    def create(self, vals_list):
        if not vals_list.get("logo"):
            vals_list["logo"] = self._get_default_favicon()
        if not vals_list.get("name") or vals_list.get("partner_id"):
            self.clear_caches()
            return super(Company, self).create(vals_list)
        partner = self.env["res.partner"].create(
            {
                "name": vals_list["name"],
                "is_company": True,
                "is_joint_venture": (self.company_type == "joint_venture"),
                "image_1920": vals_list.get("logo"),
                "email": vals_list.get("email"),
                "phone": vals_list.get("phone"),
                "website": vals_list.get("website"),
                "vat": vals_list.get("vat"),
                "country_id": vals_list.get("country_id"),
            }
        )
        # compute stored fields, for example address dependent fields
        partner.flush()
        vals_list["partner_id"] = partner.id
        self.clear_caches()
        company = super(Company, self).create(vals_list)
        # The write is made on the user to set it automatically in the multi company group.
        self.env.user.write({"company_ids": [Command.link(company.id)]})

        # Make sure that the selected currency is enabled
        if vals_list.get("currency_id"):
            currency = self.env["res.currency"].browse(vals_list["currency_id"])
            if not currency.active:
                currency.write({"active": True})
        return company
