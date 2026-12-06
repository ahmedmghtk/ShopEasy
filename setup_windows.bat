@echo off
chcp 65001 >nul
echo ============================================================
echo        SHOPEASY - INSTALLATION AUTOMATIQUE WINDOWS
echo ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python 3 n'est pas detecte dans votre PATH.
    echo Installez Python 3.10+ depuis https://www.python.org/downloads/
    echo en cochant "Add Python to PATH".
    pause
    exit /b 1
)

if not exist "venv" (
    echo [1/6] Creation de l'environnement virtuel venv...
    python -m venv venv
) else (
    echo [1/6] Environnement virtuel venv deja present.
)

echo [2/6] Installation des dependances...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERREUR] Echec de l'installation des dependances.
    pause
    exit /b 1
)

if not exist ".env" (
    echo [3/6] Creation du fichier .env depuis .env.example...
    copy .env.example .env >nul
)

echo [4/6] Creation et application des migrations...
python manage.py makemigrations accounts products cart orders payments reviews core dashboard
python manage.py migrate
if errorlevel 1 (
    echo [ERREUR] Echec des migrations.
    pause
    exit /b 1
)

echo [5/6] Generation des donnees de demonstration (16 produits + images + comptes)...
python manage.py seed_data
if errorlevel 1 (
    echo [ERREUR] Echec du chargement des donnees.
    pause
    exit /b 1
)

echo [6/6] Execution des tests automatises...
python manage.py test
echo.
echo ============================================================
echo  ShopEasy est pret !
echo    Admin  : admin@shopeasy.com  / Admin1234!
echo    Client : client@shopeasy.com / Client1234!
echo    URL    : http://127.0.0.1:8000/
echo    Admin  : http://127.0.0.1:8000/admin-panel/
echo ============================================================
python manage.py runserver
pause
