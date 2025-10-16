# -*- coding: utf-8 -*-
{
    'name': "Pasha Helpdesk Repair",

    'summary': "Helpdesk and Repair Management Integration",

    'description': """
                           This module integrates helpdesk management with repair services for Pasha Group.
                           Features include:
                           - Link helpdesk tickets with repair orders
                           - Track repair progress through helpdesk
                           - Customer communication for repair status
                           - Quality control integration for repairs
                       """,

    'author': "MISL Team",
    'website': "https://mirinfosys.com/",

    'category': 'Services/Helpdesk',
    'version': '18.0.1.0.6',

    # any module necessary for this one to work correctly
    'depends': ['base', 'helpdesk', 'repair', 'helpdesk_repair', 'quality_control'],

    # always loaded
    'data': [
        # 'views/helpdesk_ticket_views.xml',
        'security/helpdesk_repair_groups.xml',
        'views/repair_order_view.xml',
        'views/helpdesk_ticket_view_form_inherit_stock_user.xml',
        # 'security/ir.model.access.csv',

    ],

    # only loaded in demonstration mode
    'demo': [
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
