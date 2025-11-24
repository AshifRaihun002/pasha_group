from odoo import models, api
from collections import defaultdict
from datetime import datetime
from dateutil.relativedelta import relativedelta


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    @api.model
    def get_purchase_filter_options(self):
        """Get available categories and suppliers for filters"""
        categories = self.env['product.category'].search([])
        suppliers = self.env['res.partner'].search([('supplier_rank', '>', 0)])

        return {
            'categories': [{'id': cat.id, 'name': cat.name} for cat in categories],
            'suppliers': [{'id': sup.id, 'name': sup.name} for sup in suppliers]
        }

    @api.model
    def get_po_status_counts(self, category_filter=False, supplier_filter=False, date_from=False, date_to=False):
        """Get purchase order counts by status"""
        domain = [('state', '!=', 'cancel')]

        if category_filter:
            domain.append(('product_id.categ_id', '=', int(category_filter)))
        if supplier_filter:
            domain.append(('partner_id', '=', int(supplier_filter)))
        if date_from:
            domain.append(('order_id.date_order', '>=', date_from))
        if date_to:
            domain.append(('order_id.date_order', '<=', date_to))

        orders = self.env['purchase.order'].search([])

        pending_count = 0
        approved_count = 0
        cancelled_count = 0
        sent_count = 0

        for order in orders:
            if order.state in ['draft', 'sent', 'to approve']:
                pending_count += 1
                if order.state == 'sent':
                    sent_count += 1
            elif order.state in ['purchase', 'done']:
                approved_count += 1
            elif order.state == 'cancel':
                cancelled_count += 1

        return {
            'pending': pending_count,
            'approved': approved_count,
            'cancelled': cancelled_count,
            'sent': sent_count,
            'total': pending_count + approved_count + cancelled_count
        }

    @api.model
    def open_purchase_orders_by_status(self, status_type):
        """
        Open a list view of purchase orders filtered by status type

        :param status_type: 'pending', 'approved', 'cancelled', or 'sent'
        :return: action dictionary to open purchase order list view
        """
        # Define domain based on status type
        domain = []
        view_name = ''

        if status_type == 'pending':
            domain = [('state', 'in', ['draft', 'sent', 'to approve'])]
            view_name = 'Pending Approval Purchase Orders'
        elif status_type == 'approved':
            domain = [('state', 'in', ['purchase', 'done'])]
            view_name = 'Approved Purchase Orders'
        elif status_type == 'cancelled':
            domain = [('state', '=', 'cancel')]
            view_name = 'Cancelled Purchase Orders'
        elif status_type == 'sent':
            domain = [('state', '=', 'sent')]
            view_name = 'RFQ Sent Purchase Orders'

        # Use the standard purchase order action as base
        action = self.env.ref('purchase.purchase_rfq').read()[0]

        # Override with our custom values
        action.update({
            'name': view_name,
            'domain': domain,
            'context': {'create': False},
        })

        return action

    @api.model
    def get_po_status_chart_data(self, category_filter=False, supplier_filter=False, date_from=False, date_to=False):
        """Get data for pie chart showing PO status distribution"""
        # No filtering applied - always show all orders
        orders = self.env['purchase.order'].search([])

        status_counts = {
            'Draft': 0,
            'RFQ Sent': 0,
            'To Approve': 0,
            'Purchase Order': 0,
            'Locked': 0,
            'Cancelled': 0
        }

        for order in orders:
            if order.state == 'draft':
                status_counts['Draft'] += 1
            elif order.state == 'sent':
                status_counts['RFQ Sent'] += 1
            elif order.state == 'to approve':
                status_counts['To Approve'] += 1
            elif order.state == 'purchase':
                status_counts['Purchase Order'] += 1
            elif order.state == 'done':
                status_counts['Locked'] += 1
            elif order.state == 'cancel':
                status_counts['Cancelled'] += 1

        return {
            'labels': list(status_counts.keys()),
            'counts': list(status_counts.values())
        }

    @api.model
    def get_top_products_by_amount(self, top_count=5, category_filter=False,
                                   supplier_filter=False, date_from=False, date_to=False):
        """Get top N products by total amount spent"""
        domain = [('state', 'in', ['purchase', 'done'])]

        if category_filter:
            domain.append(('product_id.categ_id', '=', int(category_filter)))
        if supplier_filter:
            domain.append(('partner_id', '=', int(supplier_filter)))
        if date_from:
            domain.append(('order_id.date_order', '>=', date_from))
        if date_to:
            domain.append(('order_id.date_order', '<=', date_to))

        lines = self.search(domain)

        # Group by product
        product_data = defaultdict(lambda: {'quantity': 0, 'amount': 0, 'name': ''})

        for line in lines:
            product = line.product_id
            if product:
                product_data[product.id]['name'] = product.name
                product_data[product.id]['quantity'] += line.product_qty
                product_data[product.id]['amount'] += line.price_subtotal

        # Sort by amount descending and limit to top_count
        sorted_products = sorted(
            product_data.items(),
            key=lambda x: x[1]['amount'],
            reverse=True
        )[:top_count]

        labels = [prod[1]['name'] for prod in sorted_products]
        quantities = [prod[1]['quantity'] for prod in sorted_products]
        amounts = [prod[1]['amount'] for prod in sorted_products]

        return {
            'labels': labels,
            'quantities': quantities,
            'amounts': amounts
        }

    @api.model
    def get_top_products_by_category(self, top_count=5, category_filter=False,
                                     supplier_filter=False, date_from=False, date_to=False):
        """Get top N products grouped by category with total spending"""
        domain = [('state', 'in', ['purchase', 'done'])]

        if category_filter:
            domain.append(('product_id.categ_id', '=', int(category_filter)))
        if supplier_filter:
            domain.append(('partner_id', '=', int(supplier_filter)))
        if date_from:
            domain.append(('order_id.date_order', '>=', date_from))
        if date_to:
            domain.append(('order_id.date_order', '<=', date_to))

        lines = self.search(domain)

        # Group by category
        category_data = defaultdict(lambda: {
            'category_name': '',
            'total_amount': 0,
            'total_quantity': 0
        })

        for line in lines:
            product = line.product_id
            category = product.categ_id if product else None

            if product and category:
                cat_id = category.id
                category_data[cat_id]['category_name'] = category.name
                category_data[cat_id]['total_amount'] += line.price_subtotal
                category_data[cat_id]['total_quantity'] += line.product_qty

        # Sort categories by total amount
        sorted_categories = sorted(
            category_data.items(),
            key=lambda x: x[1]['total_amount'],
            reverse=True
        )[:top_count]

        labels = [cat_info['category_name'] for cat_id, cat_info in sorted_categories]
        amounts = [cat_info['total_amount'] for cat_id, cat_info in sorted_categories]
        quantities = [cat_info['total_quantity'] for cat_id, cat_info in sorted_categories]

        return {
            'labels': labels,
            'quantities': quantities,
            'amounts': amounts
        }

    @api.model
    def get_top_products_by_supplier(self, top_count=5, category_filter=False,
                                     supplier_filter=False, date_from=False, date_to=False):
        """Get top N products grouped by supplier with total spending"""
        domain = [('state', 'in', ['purchase', 'done'])]

        if category_filter:
            domain.append(('product_id.categ_id', '=', int(category_filter)))
        if supplier_filter:
            domain.append(('partner_id', '=', int(supplier_filter)))
        if date_from:
            domain.append(('order_id.date_order', '>=', date_from))
        if date_to:
            domain.append(('order_id.date_order', '<=', date_to))

        lines = self.search(domain)

        # Group by supplier
        supplier_data = defaultdict(lambda: {
            'supplier_name': '',
            'total_amount': 0,
            'total_quantity': 0
        })

        for line in lines:
            supplier = line.partner_id
            product = line.product_id

            if supplier and product:
                sup_id = supplier.id
                supplier_data[sup_id]['supplier_name'] = supplier.name
                supplier_data[sup_id]['total_amount'] += line.price_subtotal
                supplier_data[sup_id]['total_quantity'] += line.product_qty

        # Sort suppliers by total amount
        sorted_suppliers = sorted(
            supplier_data.items(),
            key=lambda x: x[1]['total_amount'],
            reverse=True
        )[:top_count]

        labels = [sup_info['supplier_name'] for sup_id, sup_info in sorted_suppliers]
        amounts = [sup_info['total_amount'] for sup_id, sup_info in sorted_suppliers]
        quantities = [sup_info['total_quantity'] for sup_id, sup_info in sorted_suppliers]

        return {
            'labels': labels,
            'quantities': quantities,
            'amounts': amounts
        }

    @api.model
    def get_period_comparison_data(self, period_type='month', period1='', period2=''):
        """
        Dynamic comparison for Purchase Orders:
        - Month vs Month  (period_type='month', format: 'YYYY-MM')
        - Year vs Year    (period_type='year',  format: 'YYYY')
        """

        # ---------------------------
        # 1. Validate Input Periods
        # ---------------------------
        if not period1 or not period2:
            return {
                'error': 'Both period1 and period2 must be provided.',
                'period1_label': '',
                'period2_label': '',
                'period1_amount': 0,
                'period1_count': 0,
                'period2_amount': 0,
                'period2_count': 0,
                'amount_difference': 0,
                'count_difference': 0,
                'amount_percentage_change': 0,
                'count_percentage_change': 0,
            }

        # ---------------------------
        # 2. Helper: Convert period → dates
        # ---------------------------
        def parse_period_dates(period_type, value):
            """Return (start_date, end_date, label) from input."""
            if period_type == 'month':
                year, month = map(int, value.split('-'))
                start = datetime(year, month, 1)
                end = start + relativedelta(months=1) - relativedelta(days=1)
                label = start.strftime('%B %Y')

            elif period_type == 'year':
                year = int(value)
                start = datetime(year, 1, 1)
                end = datetime(year, 12, 31)
                label = str(year)

            else:
                raise ValueError("Only 'month' and 'year' are supported")

            return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d'), label

        # ---------------------------
        # 3. Helper: Aggregate Period Data
        # ---------------------------
        def get_period_data(start, end):
            # FIX: Include ALL orders, not just 'purchase' and 'done'
            # OR adjust the states based on what you want to count
            orders = self.env['purchase.order'].search([
                ('date_order', '>=', start),
                ('date_order', '<=', end),
                # Option 1: Count ALL states
                # (remove the state filter entirely)

                # Option 2: Include more states
                # ('state', 'in', ['draft', 'sent', 'to approve', 'purchase', 'done'])

                # Option 3: Exclude only cancelled
                ('state', '!=', 'cancel')
            ])
            total_amount = sum(orders.mapped('amount_total'))

            # DEBUG: Log the data to verify
            import logging
            _logger = logging.getLogger(__name__)
            _logger.info(f"Period {start} to {end}: Found {len(orders)} orders, Total: {total_amount}")
            _logger.info(f"Order states: {orders.mapped('state')}")

            return {
                'amount': round(total_amount, 2),
                'count': len(orders),
            }

        # ---------------------------
        # 4. Parse the two periods
        # ---------------------------
        period1_start, period1_end, period1_label = parse_period_dates(period_type, period1)
        period2_start, period2_end, period2_label = parse_period_dates(period_type, period2)

        # ---------------------------
        # 5. Compute aggregates
        # ---------------------------
        p1 = get_period_data(period1_start, period1_end)
        p2 = get_period_data(period2_start, period2_end)

        # ---------------------------
        # 6. Build and return result
        # ---------------------------
        return {
            'period1_label': period1_label,
            'period2_label': period2_label,

            'period1_amount': p1['amount'],
            'period1_count': p1['count'],

            'period2_amount': p2['amount'],
            'period2_count': p2['count'],

            'amount_difference': p1['amount'] - p2['amount'],
            'count_difference': p1['count'] - p2['count'],

            'amount_percentage_change': round(
                ((p1['amount'] - p2['amount']) / p2['amount'] * 100) if p2['amount'] else 0,
                2
            ),

            'count_percentage_change': round(
                ((p1['count'] - p2['count']) / p2['count'] * 100) if p2['count'] else 0,
                2
            ),
        }

    @api.model
    def get_products_summary(self, category_filter=False, supplier_filter=False, date_from=False, date_to=False):
        """Get aggregated product summary with PO numbers, total amount and quantity"""
        domain = [('state', '!=', 'cancel')]

        if category_filter:
            domain.append(('product_id.categ_id', '=', int(category_filter)))
        if supplier_filter:
            domain.append(('order_id.partner_id', '=', int(supplier_filter)))
        if date_from:
            domain.append(('order_id.date_order', '>=', date_from))
        if date_to:
            domain.append(('order_id.date_order', '<=', date_to))

        # Fetch all purchase order lines matching the filters
        po_lines = self.search(domain)

        # Group by product
        product_data = {}
        for line in po_lines:
            product_id = line.product_id.id
            if product_id not in product_data:
                product_data[product_id] = {
                    'product_name': line.product_id.name or 'Unknown Product',
                    'po_numbers': set(),
                    'total_amount': 0.0,
                    'total_quantity': 0.0,
                }

            product_data[product_id]['po_numbers'].add(line.order_id.name)
            product_data[product_id]['total_amount'] += line.price_subtotal
            product_data[product_id]['total_quantity'] += line.product_qty

        # Convert to list format for frontend
        result = []
        for product_id, data in product_data.items():
            result.append({
                'product_id': product_id,
                'product_name': data['product_name'],
                'po_numbers': ', '.join(sorted(data['po_numbers'])),
                'total_amount': round(data['total_amount'], 2),
                'total_quantity': round(data['total_quantity'], 2),
            })

        # Sort by total amount descending
        result.sort(key=lambda x: x['total_amount'], reverse=True)

        return result