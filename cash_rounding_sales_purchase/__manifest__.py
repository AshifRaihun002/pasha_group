# -*- coding: utf-8 -*-
{
    'name': 'Cash Rounding for Sales & Purchase Orders',
    'version': '18.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': 'Apply cash rounding to Sales Orders and Purchase Orders',
    'description': """
Cash Rounding for Sales & Purchase Orders
==========================================
This module extends the cash rounding feature from invoices/bills to sales orders and purchase orders.

Features:
---------
* Add cash rounding field to sales orders
* Add cash rounding field to purchase orders
* Automatically compute rounding amounts based on the same configuration used for invoices
* Support both rounding strategies:
    - Add a rounding line
    - Modify tax amount (biggest tax)
* Display rounding information in order forms and printed reports
    """,
    'author': 'Md. Shihab Uddin',
    'website': 'https://www.mirinfosys.com',
    'depends': [
        'account',
        'sale',
        'purchase',
        'bdfp_vds_tds',
    ],
    'data': [
        'views/account_tax_views.xml',
        'views/sale_order_views.xml',
        'views/purchase_order_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
