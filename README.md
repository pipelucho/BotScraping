# Scraping Dashboard

Panel administrativo Django para gestionar bots de scraping de forma centralizada.

## Características

- 🤖 **Gestión de Bots**: Ejecuta múltiples bots de scraping desde un panel web
- 📊 **Dashboard**: Monitoreo en tiempo real de tareas y estadísticas
- 🔄 **Tareas Asíncronas**: Procesamiento en segundo plano con Celery
- 📈 **Progreso en Tiempo Real**: Seguimiento del progreso de cada bot
- 🛡️ **Manejo de Errores**: Sistema robusto de logging y recuperación
- 🎯 **Modular**: Fácil agregar nuevos bots de scraping

## Estructura del Proyecto

```
scraping/
├── scraping_project/          # Configuración principal Django
├── apps/
│   ├── dashboard/            # Panel administrativo
│   ├── scraping_manager/     # Gestión de tareas y bots
│   └── products/            # Modelos de productos
├── bots/                    # Bots de scraping
│   ├── amazon_scraper.py
│   ├── aliexpress_scraper.py
│   └── ...
├── templates/               # Templates HTML
├── static/                  # Archivos estáticos
└── logs/                   # Archivos de log
```

## Instalación

1. **Clonar y configurar entorno**:
   ```bash
   cd scraping
   python -m venv venv
   .\venv\Scripts\Activate.ps1  # Windows
   pip install -r requirements.txt
   ```

2. **Configurar variables de entorno**:
   ```bash
   cp .env.example .env
   # Editar .env con tus configuraciones
   ```

3. **Configurar base de datos**:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser
   ```

4. **Iniciar servicios**:
   ```bash
   # Terminal 1: Django
   python manage.py runserver
   
   # Terminal 2: Celery Worker
   celery -A scraping_project worker --loglevel=info
   
   # Terminal 3: Redis (si no está instalado como servicio)
   redis-server
   ```

## Uso

### Acceder al Dashboard
- Navega a: `http://localhost:8000`
- Usa las credenciales del superusuario creado

### Agregar un Nuevo Bot

1. Crear archivo en `bots/mi_nuevo_bot.py`:
   ```python
   BOT_NAME = "Mi Nuevo Bot"
   BOT_DESCRIPTION = "Descripción del bot"
   BOT_PARAMETERS = {
       "parametro1": {
           "type": "string",
           "required": True,
           "description": "Descripción del parámetro"
       }
   }
   
   def run_scraper(parameters, progress_callback=None):
       # Tu lógica de scraping aquí
       if progress_callback:
           progress_callback(50, "Procesando...")
       
       return {"resultados": "datos"}
   ```

2. El bot aparecerá automáticamente en el dashboard

### Ejecutar un Bot
- Ve a "Gestionar Bots" en el dashboard
- Selecciona el bot y configura parámetros
- Haz clic en "Ejecutar"
- Monitorea el progreso en tiempo real

## Tecnologías

- **Backend**: Django 5.0, Django REST Framework
- **Tareas Asíncronas**: Celery + Redis
- **Scraping**: BeautifulSoup, Selenium, Requests
- **Frontend**: Bootstrap 5, jQuery
- **Base de Datos**: SQLite (desarrollo), PostgreSQL (producción)

## Contribuir

1. Fork el proyecto
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

## Licencia

MIT License
