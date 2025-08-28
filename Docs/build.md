# 1. Navigate to project directory

cd C:\Users\akash\Downloads\Cashbook

# 2. Activate virtual environment FIRST

.venv\Scripts\activate

# 3. Verify PyInstaller is available

python -m pip list | findstr pyinstaller

# 4. Install PyInstaller if needed

python -m pip install pyinstaller

# 5. Navigate to setup files

cd setup_files

# 6. Build the application

python -m PyInstaller --clean cashbook.spec

# 7. Return to project root

cd ..

# 8. Create distribution folder

mkdir exe_dist

# 9. Copy files

Copy-Item setup_files\dist\Cashbook.exe exe_dist\
Copy-Item -Recurse resources exe_dist\
Copy-Item -Recurse report_templates exe_dist\
Copy-Item -Recurse archived_companies exe_dist\
Copy-Item -Recurse data exe_dist\
Copy-Item users.db exe_dist\
Copy-Item settings.db exe_dist\
Copy-Item admin_settings.db exe_dist\
Copy-Item admin_settings.json exe_dist\
Copy-Item app_settings.json exe_dist\
Copy-Item cloud_settings.json exe_dist\
Copy-Item display_settings.json exe_dist\
