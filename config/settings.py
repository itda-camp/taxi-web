"""taxi-web 의 Django 설정 — DB 없이 예측 API 와 화면 한 장만 낸다."""
import os

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "taxi-web-lab-only")
DEBUG = os.environ.get("DJANGO_DEBUG") == "1"
ALLOWED_HOSTS = ["*"]  # cluster 안의 Service 이름, port-forward, Load Balancer 주소로 모두 받는다
INSTALLED_APPS = ["predict"]
MIDDLEWARE = ["predict.middleware.count_requests", "django.middleware.common.CommonMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}]
USE_TZ = True
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(message)s"}},
    "handlers": {"stdout": {"class": "logging.StreamHandler", "stream": "ext://sys.stdout", "formatter": "plain"}},
    "loggers": {"predict": {"handlers": ["stdout"], "level": "INFO"}},
}
