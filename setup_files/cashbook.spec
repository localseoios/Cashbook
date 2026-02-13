# -*- mode: python ; coding: utf-8 -*-
# Cashbook v3.43.3 - PyInstaller Spec File
# Build Date: February 13, 2026

import os
import sys

block_cipher = None

# Get the absolute path to the project root
# Handle both local builds (from setup_files dir) and CI builds
spec_dir = os.path.dirname(os.path.abspath(SPEC))
project_root = os.path.dirname(spec_dir)

# Ensure we're working with the correct paths
print(f"Spec directory: {spec_dir}")
print(f"Project root: {project_root}")

a = Analysis(
    [os.path.join(project_root, 'main.py')],  # main Python script
    pathex=[project_root],
    binaries=[],
    datas=[
        # Include all necessary data files
        (os.path.join(project_root, 'resources'), 'resources'),  # Resources folder with images, icons, etc.
        (os.path.join(project_root, 'resources', 'icons'), 'resources/icons'),  # Icons subfolder
        (os.path.join(project_root, 'resources', 'admin'), 'resources/admin'),  # Admin panel icons (NEW)
        (os.path.join(project_root, 'assets'), 'assets'),        # Assets folder with fonts
        (os.path.join(project_root, 'assets', 'fonts'), 'assets/fonts'),  # Fonts subfolder
        # Include database files that should be bundled
        (os.path.join(project_root, 'users.db'), '.'),           # Users database
        (os.path.join(project_root, 'settings.db'), '.'),        # Settings database
        (os.path.join(project_root, 'admin_settings.db'), '.'),  # Admin settings database
        (os.path.join(project_root, 'qif_patterns.db'), '.'),    # QIF patterns database
        # Include application modules (these are needed for dynamic imports)
        (os.path.join(project_root, 'model'), 'model'),          # Model directory
        (os.path.join(project_root, 'view'), 'view'),            # View directory
        (os.path.join(project_root, 'view', 'components'), 'view/components'),  # View components subdirectory
        (os.path.join(project_root, 'controller'), 'controller'),# Controller directory
        (os.path.join(project_root, 'utils'), 'utils'),          # Utils directory
        (os.path.join(project_root, 'analytics'), 'analytics'),  # Analytics directory
        (os.path.join(project_root, 'reports'), 'reports'),      # Reports directory
        # Include settings files and version info
        (os.path.join(project_root, 'version_info.py'), '.'),
        # Include any template or configuration files
        (os.path.join(project_root, 'requirements.txt'), '.'),   # Requirements for reference
        # Note: logs/ directory is created at runtime by performance_logger.py
    ],
    hiddenimports=[
        # GUI libraries
        'tkinter',
        'tkinter.ttk',
        'tkinter.messagebox',
        'tkinter.filedialog',
        'tkinter.font',
        'tkinter.simpledialog',
        'ttkbootstrap',
        'ttkbootstrap.constants',
        'ttkbootstrap.dialogs',
        'ttkbootstrap.scrolled',
        'ttkbootstrap.tooltip',
        'ttkbootstrap.toast',
        'ttkbootstrap.style',
        'ttkbootstrap.window',
        # Database
        'sqlite3',
        # Data visualization
        'matplotlib',
        'matplotlib.backends.backend_tkagg',
        'matplotlib.pyplot',
        'matplotlib.figure',
        'numpy',
        # PDF generation
        'reportlab',
        'reportlab.lib',
        'reportlab.lib.pagesizes',
        'reportlab.lib.styles',
        'reportlab.lib.colors',
        'reportlab.lib.units',
        'reportlab.pdfgen',
        'reportlab.pdfgen.canvas',
        'reportlab.platypus',
        'reportlab.platypus.doctemplate',
        'reportlab.platypus.paragraph',
        'reportlab.platypus.tables',
        'reportlab.platypus.flowables',
        # Image processing
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
        'PIL.ImageDraw',
        # Email functionality
        'smtplib',
        'email',
        'email.mime',
        'email.mime.text',
        'email.mime.multipart',
        'email.mime.base',
        # Standard libraries that might be needed
        'datetime',
        'os',
        'sys',
        'json',
        'csv',
        're',
        'time',
        'calendar',
        'math',
        'decimal',
        'uuid',
        'hashlib',
        'base64',
        'urllib',
        'urllib.parse',
        'threading',
        'logging',
        # Data processing and analytics
        'pandas',
        'pandas._libs',
        'pandas._libs.tslibs',
        'pandas._libs.tslibs.np_datetime',
        'openpyxl',
        'openpyxl.styles',
        'openpyxl.utils',
        'scikit-learn',
        'sklearn',
        'sklearn.preprocessing',
        'sklearn.cluster',
        'sklearn.metrics',
        'qifparse',
        # Cloud storage
        'dropbox',
        'google',
        'google.auth',
        'google.oauth2',
        'googleapiclient',
        'google_auth_httplib2',
        'google_auth_oauthlib',
        'msal',
        'boto3',
        'botocore',
        'cryptography',
        'keyring',
        'requests_oauthlib',
        'tqdm',
        # System monitoring (optional)
        'psutil',
        # Application modules - all specific modules
        'analytics.advanced_analytics',
        'model.database',
        'model.bank_format_template',
        'model.transaction',
        'model.account',
        'model.category',
        'model.user',
        'model.company',
        'model.base_model',
        'model.advanced_financial_reports',
        'model.application_settings',
        'model.audit_trail',
        'model.bank_reconciliation',
        'model.bank_statement_transaction',
        'model.bill',
        'model.bill_reminder',
        'model.budget_management',
        'model.chart_of_accounts',
        'model.client',
        'model.currency',
        'model.custom_report',
        'model.data_visualization',
        'model.financial_reports',
        'model.invoice',
        'model.invoice_complete',
        'model.invoice_fixed',
        'model.invoice_fixed_rest',
        'model.invoice_payment',
        'model.invoice_template',
        'model.journal_entry',
        'model.report_framework',
        'model.report_templates',
        'model.rules_engine',
        'model.specialized_financial_reports',
        'model.split_transaction',
        'model.transaction_model',
        'model.transaction_reports',
        'model.trial_balance',
        'model.company_registry',
        'model.company_category',
        'model.gst_calculator',
        'model.gst_report',
        'model.gst_manager',
        'model.service_manager',
        'model.similarity_engine',
        'model.auto_categorization_service',
        'model.currency_manager',
        'model.share_history',
        'view.login_frame',
        'view.main_app',
        'view.company_frame',
        'view.admin_frame',
        'view.client_frame',
        'view.reports_frame',
        'view.reports_main_frame',
        'view.account_dashboard_frame',
        'view.account_management_frame',
        'view.admin_frame_redesigned',
        'view.advanced_financial_reports_frame',
        'view.app',
        'view.application_settings_frame',
        'view.bank_reconciliation_frame',
        'view.bill_entry_frame',
        'view.bill_payment_frame',
        'view.bills_dashboard_frame',
        'view.budget_management_frame',
        'view.category_management_frame',
        'view.chart_of_accounts_frame',
        'view.charts_frame',
        'view.client_management_frame',
        'view.company',
        'view.components.advanced_search_dialog',
        'view.components.chart_visualization',
        'view.components.custom_report_builder',
        'view.components.date_picker',
        'view.components.global_search_widget',
        'view.components.invoice_item_entry',
        'view.components.search_results_manager',
        'view.components.validation_widgets',
        'view.currency_management_frame',
        'view.dashboard',
        'view.email_history_frame',
        'view.email_settings_frame',
        'view.email_templates_frame',
        'view.import_frame',
        'view.invoice_dashboard_frame',
        'view.invoice_email_dialog',
        'view.invoice_entry_frame',
        'view.invoice_payment_frame',
        'view.invoice_template_frame',
        'view.journal_entry_frame',
        'view.journal_entry_list_frame',
        'view.login',
        'view.multi_currency_reports_frame',
        'view.multi_currency_transaction_frame',
        'view.reconciliation_frame',
        'view.reminder_settings_frame',
        'view.rules_frame',
        'view.share_frame',
        'view.simple_split_dialog',
        'view.split_transaction_frame',
        'view.trial_balance_frame',
        'view.ui_components',
        'view.visualization',
        'view.company_category_management_frame',
        'view.improved_transaction_dialog',
        'view.simple_rules_frame',
        'view.simple_split_management_frame',
        'view.categorization_suggestion_dialog',
        'view.processing_dialog',
        'view.transaction_rules_frame',
        'view.smart_categorization_frame',
        'controller.auth',
        'controller.company',
        'controller.transaction',
        'utils.database_migration',
        'utils.bank_statement_importer',
        'utils.import_handlers',
        'utils.export_handlers',
        'utils.font_manager',
        'utils.font_helper',
        'utils.activity_logger',
        'utils.app_initialization',
        'utils.bank_reconciliation_manager',
        'utils.cloud_storage',
        'utils.company_export_import',
        'utils.duplicate_detector',
        'utils.email_distribution',
        'utils.email_service',
        'utils.enhanced_export_handlers',
        'utils.error_handling',
        'utils.global_search',
        'utils.help_system',
        'utils.pdf_generator',
        'utils.responsive_utils',
        'utils.transaction_matcher',
        'utils.validation_framework',
        'utils.visualization',
        'utils.admin_icons',
        'utils.intelligent_qif_parser',
        'utils.currency_utils',
        'utils.performance_logger',
        'utils.performance_indexes',
        'utils.background_processor',
        'utils.optimized_import_manager',
        'utils.chart_performance_optimizer',
        'utils.threaded_chart_generator',
        'utils.background_worker',
        'model.similarity_engine_optimized',
        'model.smart_categorization_manager',
        'view.components.notification_system',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude only safe modules to reduce size
        'tkinter.test',
        'test',
        'unittest',
        'pdb',
        'turtle',
        'turtledemo'
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='Cashbook',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to False for a GUI application without console
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(project_root, 'resources', 'logo.ico'),  # Path to application icon
    version=os.path.join(spec_dir, 'file_version_info.txt'),  # File version info with author details
    onefile=False,  # PERFORMANCE: Directory mode for fast startup (3-5x faster than onefile)
    uac_admin=False,  # Don't require admin privileges
    uac_uiaccess=False
)
