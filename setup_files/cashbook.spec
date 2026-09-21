# -*- mode: python ; coding: utf-8 -*-
# Cashbook v4.0.0 - PyInstaller Spec File
# Directory-mode build for fast startup

import os
import sys

# Get the absolute path to the project root
spec_dir = os.path.dirname(os.path.abspath(SPEC))
project_root = os.path.dirname(spec_dir)

print(f"Spec directory: {spec_dir}")
print(f"Project root: {project_root}")

# Helper function to add directory if it exists
def add_data_dir(source_dir, dest_dir):
    """Add directory to datas if it exists, otherwise skip"""
    full_path = os.path.join(project_root, source_dir)
    if os.path.exists(full_path):
        print(f"[OK] Including: {source_dir}")
        return (full_path, dest_dir)
    else:
        print(f"[SKIP] Not found: {source_dir}")
        return None

def add_data_file(source_file, dest_dir):
    """Add file to datas if it exists, otherwise skip"""
    full_path = os.path.join(project_root, source_file)
    if os.path.exists(full_path):
        print(f"[OK] Including: {source_file}")
        return (full_path, dest_dir)
    else:
        print(f"[SKIP] Not found: {source_file}")
        return None

# Build datas list with only existing files/directories
datas_list = []

# Add resources (read-only assets bundled into EXE)
for item in [
    add_data_dir('resources', 'resources'),
    add_data_dir('resources/icons', 'resources/icons'),
    add_data_dir('resources/admin', 'resources/admin'),
    add_data_dir('resources/fonts', 'resources/fonts'),
    add_data_dir('resources/Transaction', 'resources/Transaction'),
    add_data_dir('resources/Data Management', 'resources/Data Management'),
    add_data_dir('resources/Operations', 'resources/Operations'),
    add_data_dir('resources/Analysis', 'resources/Analysis'),
    add_data_dir('resources/Help', 'resources/Help'),
    add_data_dir('resources/Import Export', 'resources/Import Export'),
]:
    if item:
        datas_list.append(item)

# Add template databases (settings.db for default templates, qif_patterns.db)
# NOTE: Do NOT ship users.db — it contains production credentials.
# The app creates users.db automatically on first run.
for db_file in ['settings.db', 'qif_patterns.db']:
    item = add_data_file(db_file, '.')
    if item:
        datas_list.append(item)

# Add application modules (required for dynamic imports)
# NOTE: 'reports' (project-root) is intentionally NOT bundled here - it's
# a runtime-created report-cache output directory (gitignored, populated
# per-machine as reports are generated), not source code. Bundling it
# would ship whatever cache files happen to exist on the build machine
# to every customer install.
for module_dir in ['model', 'view', 'view/admin', 'view/components', 'security', 'utils', 'analytics']:
    item = add_data_dir(module_dir, module_dir)
    if item:
        datas_list.append(item)

# Add version info
for other_file in ['version_info.py']:
    item = add_data_file(other_file, '.')
    if item:
        datas_list.append(item)

a = Analysis(
    [os.path.join(project_root, 'main.py')],
    pathex=[project_root],
    binaries=[],
    datas=datas_list,
    hiddenimports=[
        # GUI libraries — tkinter is usually auto-detected but ttkbootstrap needs hints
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
        'fitz',
        'pymupdf',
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
        # Data processing and analytics
        'pandas',
        'pandas._libs',
        'pandas._libs.tslibs',
        'pandas._libs.tslibs.np_datetime',
        'openpyxl',
        'openpyxl.styles',
        'openpyxl.utils',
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
        # Drag-and-drop support
        'tkinterdnd2',
        # System monitoring
        'psutil',
        # Application modules
        'analytics.advanced_analytics',
        'model.database',
        'model.bank_format_template',
        'model.transaction',
        'model.account',
        'model.category',
        'model.user',
        'model.base_model',
        'model.application_settings',
        'model.audit_trail',
        'model.bank_reconciliation',
        'model.bank_statement_transaction',
        'model.bill',
        'model.bill_reminder',
        'model.chart_of_accounts',
        'model.client',
        'model.currency',
        'model.invoice',
        'model.invoice_payment',
        'model.invoice_template',
        'model.journal_entry',
        'model.rules_engine',
        'model.split_transaction',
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
        'view.admin',
        'view.admin.overview_mixin',
        'view.admin.user_mixin',
        'view.admin.company_mixin',
        'view.admin.settings_mixin',
        'view.admin.backup_mixin',
        'view.admin.help_mixin',
        'view.admin.dialogs',
        'view.client_frame',
        'view.reports_main_frame',
        'view.account_dashboard_frame',
        'view.account_management_frame',
        'view.bank_reconciliation_frame',
        'view.bill_entry_frame',
        'view.bill_payment_frame',
        'view.bills_dashboard_frame',
        'view.category_management_frame',
        'view.chart_of_accounts_frame',
        'view.charts_frame',
        'view.client_management_frame',
        'view.components.chart_visualization',
        'view.components.date_picker',
        'view.components.invoice_item_entry',
        'view.currency_management_frame',
        'view.dashboard_base',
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
        'view.reminder_settings_frame',
        'view.share_frame',
        'view.simple_split_dialog',
        'view.split_transaction_frame',
        'view.company_category_management_frame',
        'view.improved_transaction_dialog',
        'view.simple_split_management_frame',
        'view.categorization_suggestion_dialog',
        'view.processing_dialog',
        'view.transaction_rules_frame',
        'view.smart_categorization_frame',
        'utils.database_migration',
        'utils.bank_statement_importer',

        'utils.font_manager',
        'utils.font_helper',
        'utils.activity_logger',
        'utils.app_initialization',
        'utils.bank_reconciliation_manager',
        'utils.cloud_storage',
        'utils.company_export_import',
        'utils.duplicate_detector',
        'utils.email_service',

        'utils.error_handling',
        'utils.help_system',
        'utils.help_content',
        'utils.help_dialogs',
        'utils.help_tour',
        'utils.help_menu',
        'utils.help_tooltips',
        'utils.pdf_generator',
        'utils.responsive_utils',
        'utils.transaction_matcher',
        'utils.visualization',
        'utils.admin_icons',
        'utils.intelligent_qif_parser',
        'utils.currency_utils',
        'utils.db_utils',
        'utils.dialog_utils',
        'utils.theme_manager',
        'utils.tooltip_utils',
        'utils.autocomplete_mixin',
        'utils.performance_logger',
        'utils.performance_indexes',
        'utils.background_processor',
        'utils.optimized_import_manager',
        'utils.chart_performance_optimizer',
        'utils.threaded_chart_generator',
        'utils.background_worker',
        'model.smart_categorization_manager',
        'view.components.notification_system',
        # Security / RBAC - permission checks throughout model/ route
        # through require_permission(), which does a deferred, in-function
        # import of RBACManager; listed explicitly rather than relying on
        # PyInstaller's static analysis to always catch it.
        'security.security_context',
        'security.rbac_manager',
        'security.security_audit',
        # Report framework (model/reports/) - GSTReturnReport and every
        # standard report extend BaseReport from here.
        'model.reports.base_report',
        'model.reports.db_manager',
        'model.reports.cache_manager',
        'model.reports.formatters',
        'model.reports.audit_trail_report',
        'model.reports.cash_flow_report',
        'model.reports.chart_of_accounts_report',
        'model.reports.detailed_transaction_report',
        'model.reports.profit_loss_report',
        'model.reports.trial_balance_report',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Test frameworks
        'tkinter.test',
        'test',
        'unittest',
        'pytest',
        'pdb',
        'doctest',
        # Graphics / UI not needed
        'turtle',
        'turtledemo',
        # Development tools
        'setuptools',
        'pip',
        'distutils',
        # Unused standard library
        'xmlrpc',
        'lib2to3',
        'idlelib',
        'ensurepip',
    ],
    noarchive=False,
)

pyz = PYZ(
    a.pure,
    a.zipped_data,
)

# EXE: Only scripts go here for directory mode
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,  # Required for directory mode — binaries go in COLLECT
    name='Cashbook',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # Disabled: UPX causes antivirus false positives on Windows
    console=False,  # GUI application — no console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(project_root, 'resources', 'logo.ico'),
    version=os.path.join(spec_dir, 'file_version_info.txt'),
    uac_admin=False,
    uac_uiaccess=False,
    manifest="""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0"
          xmlns:asmv3="urn:schemas-microsoft-com:asm.v3">
  <asmv3:application>
    <asmv3:windowsSettings>
      <dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware>
      <dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness>
    </asmv3:windowsSettings>
  </asmv3:application>
</assembly>""",
)

# COLLECT: Gathers EXE + all binaries/data into a directory
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Cashbook',
)
