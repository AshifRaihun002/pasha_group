from odoo import models, api, fields, _
from odoo.exceptions import UserError, AccessError


class InheritProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_product_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_product_manage'):
            raise AccessError(_("You do not have permission to create Product Template !"))
        return super(InheritProductTemplate, self).create(vals_list)

    def write(self, values):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_product_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_product_manage'):
            raise AccessError(_("You do not have permission to Edit/Modify Product Template !"))
        return super(InheritProductTemplate, self).write(values)

    def unlink(self):
        res = super(InheritProductTemplate, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_product_delete'):
                raise UserError(
                    _("Oh! You don't have the access right to Delete the Products!\n Please Contact with the Administrator."))
        return res

    @api.onchange('type')
    def _compute_is_storable(self):
        for rec in self:
            if rec.type == 'consu':
                rec.filtered(lambda t: t.type == 'consu').write({'is_storable': True})
            else:
                rec.filtered(lambda t: t.type != 'consu' and t.is_storable).write({'is_storable': False})

class InheritProductVariant(models.Model):
    _inherit = 'product.product'

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_product_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_product_manage'):
            raise AccessError(_("You do not have permission to create Product's Variant !"))
        return super(InheritProductVariant, self).create(vals_list)

    def write(self, values):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_product_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_product_manage'):
            raise AccessError(_("You do not have permission to Edit/modify Product's Variant !"))
        return super(InheritProductVariant, self).write(values)

    def unlink(self):
        res = super(InheritProductVariant, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_product_delete'):
                raise UserError(
                    _("Oh! You don't have the access right to Delete the Product's Variant!\n Please Contact with the Administrator."))
        return res

    @api.onchange('type')
    def _compute_is_storable(self):
        for rec in self:
            if rec.type == 'consu':
                rec.filtered(lambda t: t.type == 'consu').write({'is_storable': True})
            else:
                rec.filtered(lambda t: t.type != 'consu' and t.is_storable).write({'is_storable': False})


class InheritProductCategory(models.Model):
    _inherit = 'product.category'

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_product_category_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_product_category_manage'):
            raise AccessError(_("You do not have permission to create Product's Category !"))
        return super(InheritProductCategory, self).create(vals_list)

    def write(self, values):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_product_category_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_product_category_manage'):
            raise AccessError(_("You do not have permission to Edit/modify Product's Category !"))
        return super(InheritProductCategory, self).write(values)

    def unlink(self):
        res = super(InheritProductCategory, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_product_category_delete'):
                raise UserError(
                    _("Oh! You don't have the access right to Delete the Product's Category!\n Please Contact with the Administrator."))
        return res


class InheritProductUoM(models.Model):
    _inherit = 'uom.uom'

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_uom_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_uom_manage'):
            raise AccessError(_("You do not have permission to create Unit of Measure !"))
        return super(InheritProductUoM, self).create(vals_list)

    def write(self, values):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_uom_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_uom_manage'):
            raise AccessError(_("You do not have permission to Edit/modify Unit of Measure !"))
        return super(InheritProductUoM, self).write(values)


    def unlink(self):
        res = super(InheritProductUoM, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_uom_delete'):
                raise UserError(
                    _("Oh! You don't have the access right to Delete the Products Unit Of Measure!\n Please Contact with the Administrator."))
        return res


class InheritProductUoMCateg(models.Model):
    _inherit = 'uom.category'

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_uom_categ_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_uom_categ_manage'):
            raise AccessError(_("You do not have permission to create Unit of Measure Category !"))
        return super(InheritProductUoMCateg, self).create(vals_list)

    def write(self, values):
        if self.env.user.has_group(
                'sales_delivery_report.grp_cap_uom_categ_read') and not self.env.user.has_group(
            'sales_delivery_report.grp_cap_uom_categ_manage'):
            raise AccessError(_("You do not have permission to Edit/modify Unit of Measure Category !"))
        return super(InheritProductUoMCateg, self).write(values)

    def unlink(self):
        res = super(InheritProductUoMCateg, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_uom_categ_delete'):
                raise UserError(
                    _("Oh! You don't have the access right to Delete the Products Unit Of Measure's Category!\n Please Contact with the Administrator."))
        return res
