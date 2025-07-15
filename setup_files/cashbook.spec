# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

# Get the absolute path to the project root
project_root = os.path.abspath('..')

a = Analysis(
    ['../main.py'],  # main Python script
    pathex=[project_root],
    binaries=[],
    datas=[
        # Include all necessary data files
        ('../resources', 'resources'),  # Resources folder with images, icons, etc.
        ('../resources/icons', 'resources/icons'),  # Icons subfolder
        ('../assets', 'assets'),        # Assets folder with fonts
        ('../assets/fonts', 'assets/fonts'),  # Fonts subfolder
        # Include specific database files that should be bundled
        ('../users.db', '.'),           # Users database
        ('../settings.db', '.'),        # Settings database
        # Include application modules (these are needed for dynamic imports)
        ('../model', 'model'),          # Model directory
        ('../view', 'view'),            # View directory
        ('../controller', 'controller'),# Controller directory
        ('../utils', 'utils'),          # Utils directory
        ('../reports', 'reports'),      # Reports directory
        # Include any template or configuration files
        ('../requirements.txt', '.'),   # Requirements for reference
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
        'reportlab.pdfgen',
        'reportlab.pdfgen.canvas',
        'reportlab.platypus',
        'reportlab.platypus.doctemplate',
        'reportlab.platypus.paragraph',
        'reportlab.platypus.tables',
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
        # Application modules - all specific modules
        'model.database',
        'model.bank_format_template',
        'model.transaction',
        'model.account',
        'model.category',
        'model.user',
        'model.company',
        'model.base_model',
        'view.login_frame',
        'view.main_app',
        'view.company_frame',
        'view.admin_frame',
        'view.client_frame',
        'view.reports_frame',
        'controller.auth',
        'controller.company',
        'controller.transaction',
        'utils.database_migration',
        'utils.bank_statement_importer',
        'utils.import_handlers',
        'utils.export_handlers',
        'utils.font_manager',
        'utils.font_helper',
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
    icon='../resources/icon.ico',  # Path to application icon
    version='file_version_info.txt',  # File version info with author details
    onefile=True,  # Create a single executable file
    uac_admin=False,  # Don't require admin privileges
    uac_uiaccess=False
)
