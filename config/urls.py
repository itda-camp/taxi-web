"""주소와 처리하는 곳을 잇는다 — 화면(/), 준비 확인(/healthz), 지표(/metrics), API(/api/)."""
from django.urls import path

from predict import views
from predict.api import api

urlpatterns = [
    path("", views.index),
    path("healthz", views.healthz),
    path("metrics", views.metrics),
    path("api/", api.urls),
]
