from odoo import models, api
from collections import defaultdict
from datetime import datetime
from dateutil.relativedelta import relativedelta


class TenderFloating(models.Model):
    _inherit = 'tender.floating'

    @api.model
    def get_dashboard_kpi(self, domain):
        """Get KPI data for dashboard cards"""

        # Base domain
        base_domain = domain if domain else []

        # Count by state
        draft_count = self.search_count(base_domain + [('state', '=', 'draft')])
        submitted_count = self.search_count(base_domain + [('state', '=', 'submitted')])
        won_count = self.search_count(base_domain + [('state', '=', 'is_won')])
        completed_count = self.search_count(base_domain + [('state', '=', 'completed')])
        purchased_count = self.search_count(base_domain + [('state', '=', 'purchased')])
        cancelled_count = self.search_count(base_domain + [('state', '=', 'cancel')])

        # Calculate total value of won tenders
        won_tenders = self.search(base_domain + [('state', '=', 'is_won')])
        total_value = sum(tender.actual_est_total_price for tender in won_tenders)

        return {
            'draft': draft_count,
            'submitted': submitted_count,
            'won': won_count,
            'completed': completed_count,
            'purchased': purchased_count,
            'cancelled': cancelled_count,
            'totalValue': total_value
        }

    @api.model
    def get_dashboard_charts(self, domain):
        """Get chart data for dashboard"""

        base_domain = domain if domain else []
        tenders = self.search(base_domain)

        # 1. Tenders by State (Pie Chart)
        state_data = defaultdict(int)
        state_labels = {
            'draft': 'Draft',
            'confirmed': 'Confirmed',
            'purchased': 'Purchased',
            'submitted': 'Submitted',
            'is_won': 'Won',
            'completed': 'Completed',
            'cancel': 'Cancelled'
        }

        for tender in tenders:
            state_data[state_labels.get(tender.state, tender.state)] += 1

        tenders_by_state = {
            'labels': list(state_data.keys()),
            'values': list(state_data.values())
        }

        # 2. Selection Status (Doughnut Chart)
        selection_data = defaultdict(int)
        selection_labels = {
            'selected': 'Selected',
            'not_selected': 'Not Selected'
        }

        for tender in tenders:
            if tender.selection_state:
                status = selection_labels.get(tender.selection_state, 'Unknown')
                selection_data[status] += 1
            else:
                selection_data['Not Specified'] += 1

        selection_status = {
            'labels': list(selection_data.keys()),
            'values': list(selection_data.values())
        }

        # 3. Tenders by Month (Line Chart)
        month_data = defaultdict(int)

        for tender in tenders:
            if tender.create_date:
                month_key = tender.create_date.strftime('%Y-%m')
                month_label = tender.create_date.strftime('%b %Y')
                month_data[month_label] = month_data.get(month_label, 0) + 1

        # Sort by date
        sorted_months = sorted(month_data.items(), key=lambda x: datetime.strptime(x[0], '%b %Y'))

        tenders_by_month = {
            'labels': [month for month, _ in sorted_months],
            'values': [count for _, count in sorted_months]
        }

        # 4. Tender Opening Status (Bar Chart)
        opening_status_data = defaultdict(int)
        opening_status_labels = {
            'opened': 'Opened',
            'not_opened': 'Not Opened'
        }

        for tender in tenders:
            status = opening_status_labels.get(tender.opening_status, 'Unknown')
            opening_status_data[status] += 1

        tender_opening_status = {
            'labels': list(opening_status_data.keys()),
            'values': list(opening_status_data.values())
        }

        # 5. Tenders by Type (Doughnut Chart)
        type_data = defaultdict(int)
        type_labels = {
            'nct': 'National Competitive',
            'ict': 'International Competitive'
        }

        tender_type_labels = {
            'local_tender': 'Local Tender',
            'international_tender': 'International Tender'
        }

        for tender in tenders:
            # Combine procurement type and tender type
            proc_type = type_labels.get(tender.procurement_type, 'Other')
            type_data[proc_type] += 1

        tenders_by_type = {
            'labels': list(type_data.keys()),
            'values': list(type_data.values())
        }

        # 5. Top Products (Horizontal Bar Chart)
        product_data = defaultdict(lambda: {'name': '', 'quantity': 0})

        for tender in tenders:
            for line in tender.tender_line_ids:
                product = line.product_id
                if product:
                    product_data[product.id]['name'] = product.name
                    product_data[product.id]['quantity'] += line.quantity

        # Sort by quantity and get top 10
        sorted_products = sorted(
            product_data.items(),
            key=lambda x: x[1]['quantity'],
            reverse=True
        )[:10]

        top_products = {
            'labels': [prod_info['name'] for _, prod_info in sorted_products],
            'values': [prod_info['quantity'] for _, prod_info in sorted_products]
        }

        # 6. Preparation Status (Bar Chart)
        prep_status_data = defaultdict(int)
        prep_status_labels = {
            'prepared': 'Prepared',
            'not_prepared': 'Not Prepared'
        }

        for tender in tenders:
            status = prep_status_labels.get(tender.preparation_status, 'Unknown')
            prep_status_data[status] += 1

        preparation_status = {
            'labels': list(prep_status_data.keys()),
            'values': list(prep_status_data.values())
        }

        return {
            'tenders_by_state': tenders_by_state,
            'tenders_by_month': tenders_by_month,
            'tender_opening_status': tender_opening_status,
            'tenders_by_type': tenders_by_type,
            'top_products': top_products,
            'preparation_status': preparation_status
        }