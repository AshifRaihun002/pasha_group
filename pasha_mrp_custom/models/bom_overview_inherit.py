# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ReportBomStructureInherited(models.AbstractModel):
    _inherit = 'report.mrp.report_bom_structure'

    @api.model
    def _get_bom_data(self, bom, warehouse, product=False, line_qty=False, bom_line=False, level=0, parent_bom=False,
                      parent_product=False, index=0, product_info=False, ignore_stock=False,
                      simulated_leaves_per_workcenter=False):
        """Override to add recent_price to the BOM data"""

        # Get the original data
        res = super()._get_bom_data(
            bom, warehouse, product=product, line_qty=line_qty,
            bom_line=bom_line, level=level, parent_bom=parent_bom,
            parent_product=parent_product, index=index, product_info=product_info,
            ignore_stock=ignore_stock,
            simulated_leaves_per_workcenter=simulated_leaves_per_workcenter
        )

        # Add recent_price information to the main product
        company = bom.company_id or self.env.company
        if product and product.exists():
            # Get recent_price from product
            recent_price = product.recent_price or 0.0
            recent_price_uom = product.uom_id._compute_price(recent_price,
                                                             bom.product_uom_id) if product.uom_id else recent_price
            res['prod_recent_price'] = recent_price_uom * res.get('quantity', 1.0)
            res['recent_price'] = recent_price_uom

            # Add recent price cost per unit
            if res.get('quantity', 1.0) > 0:
                res['recent_price_cost_per_unit'] = recent_price_uom
            else:
                res['recent_price_cost_per_unit'] = 0.0

            # Initialize total recent price (will be updated with components only)
            res['total_recent_price'] = 0.0

        else:
            res['prod_recent_price'] = 0.0
            res['recent_price'] = 0.0
            res['recent_price_cost_per_unit'] = 0.0
            res['total_recent_price'] = 0.0

        # Calculate total recent price from components ONLY (not including finished product)
        if res.get('components'):
            components_total = sum(comp.get('prod_recent_price', comp.get('recent_price', 0) * comp.get('quantity', 0))
                                  for comp in res['components'])
            res['total_recent_price'] = components_total

        return res

    @api.model
    def _get_component_data(self, parent_bom, parent_product, warehouse, bom_line, line_quantity, level, index,
                            product_info, ignore_stock=False):
        """Override to add recent_price to component data"""

        # Get the original component data
        res = super()._get_component_data(
            parent_bom, parent_product, warehouse, bom_line,
            line_quantity, level, index, product_info, ignore_stock=ignore_stock
        )

        # Add recent_price information to components
        company = parent_bom.company_id or self.env.company
        if bom_line.product_id and bom_line.product_id.exists():
            recent_price = bom_line.product_id.recent_price or 0.0
            recent_price_uom = bom_line.product_id.uom_id._compute_price(recent_price,
                                                                         bom_line.product_uom_id) if bom_line.product_id.uom_id else recent_price
            res['prod_recent_price'] = recent_price_uom * line_quantity
            res['recent_price'] = recent_price_uom
        else:
            res['prod_recent_price'] = 0.0
            res['recent_price'] = 0.0

        return res

    @api.model
    def _get_byproducts_lines(self, product, bom, bom_quantity, level, total, index):
        """Override to add recent_price to byproducts"""

        res = super()._get_byproducts_lines(product, bom, bom_quantity, level, total, index)
        byproducts, byproduct_cost_portion = res

        # Add recent_price to byproducts
        company = bom.company_id or self.env.company
        for byproduct in byproducts:
            byproduct_product = self.env['product.product'].browse(byproduct['link_id'])
            if byproduct_product.exists():
                recent_price = byproduct_product.recent_price or 0.0
                recent_price_uom = byproduct_product.uom_id._compute_price(recent_price,
                                                                           byproduct_product.uom_id) if byproduct_product.uom_id else recent_price
                byproduct['recent_price'] = recent_price_uom
                byproduct['prod_recent_price'] = recent_price_uom * byproduct['quantity']
            else:
                byproduct['recent_price'] = 0.0
                byproduct['prod_recent_price'] = 0.0

        return (byproducts, byproduct_cost_portion)