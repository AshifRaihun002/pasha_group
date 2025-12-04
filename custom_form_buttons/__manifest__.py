# -*- coding: utf-8 -*-
{
    'name': 'Custom Form Buttons Style',
    'version': '18.1',
    'category': 'Web',
    'summary': 'Customize Save and Discard button appearance',
    'description': """
        This module customizes the appearance of Save and Discard buttons in form views
        with modern styling and consistent dimensions.
    """,
    'author': 'Asadullah Al Noman',
    'company': 'Mir Info Systems Limited',
    'maintainer': 'Mir Info Systems Limited',
    'depends': ['web'],
    'data': [],
    'assets': {
        'web.assets_backend': [
            'custom_form_buttons/static/src/xml/form_status_indicator.xml',
            'custom_form_buttons/static/src/css/form_buttons.css',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
