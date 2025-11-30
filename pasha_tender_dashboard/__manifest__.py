# -*- coding: utf-8 -*-
{
    "name": "Tender Dashboard",
    'summary': 'Dashboard for Purchase Order',
    'description': '''
  ''',
    'author': 'Asadullah Al Noman',
    'maintainer': 'MISL',
    'category': 'Uncategorized',
    'version': '18.0.0.0',
    'license': 'LGPL-3',
    "depends": ["base", "mail", 'pasha_tender'],
    "data": [
        "views/menus.xml"
    ],
    'assets': {
        'web.assets_backend': [
            'pasha_tender_dashboard/static/src/js/tender_dashboard.js',
            'pasha_tender_dashboard/static/src/xml/tender_dashboard.xml',
            'pasha_tender_dashboard/static/src/css/tender_dashboard.css',
        ],
    },
    "license": "LGPL-3",
    "installable": True,
    "auto_install": False,
    "application": True
}
