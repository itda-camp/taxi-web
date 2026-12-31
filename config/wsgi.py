"""gunicorn 이 부르는 WSGI 진입점."""
import os

from django.core.wsgi import get_wsgi_application

from config import tracing

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
tracing.start()
application = get_wsgi_application()
