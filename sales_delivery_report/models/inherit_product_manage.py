from odoo import models, fields, _
from odoo.exceptions import UserError

class InheritProductTemplate(models.Model):
    _inherit = 'product.template'

    def unlink(self):
        res = super(InheritProductTemplate, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_product_delete'):
                raise UserError(_("Oh! You don't have the access right to Delete the Products!\n Please Contact with the Administrator."))
        return res

class InheritProductVariant(models.Model):
    _inherit = 'product.product'

    def unlink(self):
        res = super(InheritProductVariant, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_product_delete'):
                raise UserError(_("Oh! You don't have the access right to Delete the Products Variants!\n Please Contact with the Administrator."))
        return res

class InheritProductCategory(models.Model):
    _inherit = 'product.category'

    def unlink(self):
        res = super(InheritProductCategory, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_product_category_delete'):
                raise UserError(_("Oh! You don't have the access right to Delete the Products Category!\n Please Contact with the Administrator."))
        return res

class InheritProductUoM(models.Model):
    _inherit = 'uom.uom'

    def unlink(self):
        res = super(InheritProductUoM, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_uom_manage'):
                raise UserError(_("Oh! You don't have the access right to Delete the Products Unit Of Measure!\n Please Contact with the Administrator."))
        return res

class InheritProductUoMCateg(models.Model):
    _inherit = 'uom.category'

    def unlink(self):
        res = super(InheritProductUoMCateg, self).unlink()
        if not self.env.is_superuser():
            if not self.env.user.has_group('sales_delivery_report.grp_cap_uom_categ_manage'):
                raise UserError(_("Oh! You don't have the access right to Delete the Products Unit Of Measure's Category!\n Please Contact with the Administrator."))
        return res
