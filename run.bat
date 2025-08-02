@echo off
REM Script para facilitar comandos comunes del proyecto

echo ====================================
echo    SCRAPING DASHBOARD - COMANDOS
echo ====================================
echo.

if "%1"=="runserver" (
    echo Iniciando servidor Django...
    venv\Scripts\python.exe manage.py runserver
    goto end
)

if "%1"=="celery" (
    echo Iniciando Celery worker...
    venv\Scripts\python.exe -m celery -A scraping_project worker --loglevel=info
    goto end
)

if "%1"=="migrate" (
    echo Aplicando migraciones...
    venv\Scripts\python.exe manage.py makemigrations
    venv\Scripts\python.exe manage.py migrate
    goto end
)

if "%1"=="superuser" (
    echo Creando superusuario...
    venv\Scripts\python.exe manage.py createsuperuser
    goto end
)

if "%1"=="install" (
    echo Instalando dependencias...
    venv\Scripts\pip.exe install -r requirements.txt
    goto end
)

if "%1"=="shell" (
    echo Iniciando shell de Django...
    venv\Scripts\python.exe manage.py shell
    goto end
)

echo Comandos disponibles:
echo   run.bat runserver    - Iniciar servidor Django
echo   run.bat celery       - Iniciar Celery worker
echo   run.bat migrate      - Aplicar migraciones
echo   run.bat superuser    - Crear superusuario
echo   run.bat install      - Instalar dependencias
echo   run.bat shell        - Abrir shell de Django
echo.

:end
