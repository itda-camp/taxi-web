"""화면 한 장과, Pod 가 요청을 받을 준비가 됐는지 답하는 주소."""
from django.http import JsonResponse
from django.shortcuts import render

from . import model


def index(request):
    """예측 화면을 낸다."""
    return render(request, "predict/index.html")


def healthz(request):
    """모델을 받아 뒀으면 200, 아직이면 503 을 답한다(readinessProbe 가 부른다)."""
    ready = model.load() is not None
    return JsonResponse({"pod": model.POD, "ready": ready}, status=200 if ready else 503)
