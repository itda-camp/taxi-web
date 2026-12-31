"""예측 API — 모델 정보(/api/model), zone 목록(/api/zones), 예측(/api/predict)."""
import json
import logging
import time
import uuid

from ninja import NinjaAPI
from ninja.errors import HttpError
from ninja.renderers import JSONRenderer
from opentelemetry import trace
from prometheus_client import Counter, Histogram

from . import model


class LineRenderer(JSONRenderer):
    """JSON 답의 끝에 줄바꿈을 붙인다. 터미널에서 불렀을 때 답이 한 줄씩 보인다."""

    def render(self, request, data, *, response_status):
        return super().render(request, data, response_status=response_status) + "\n"


api = NinjaAPI(title="taxi-web", description="MLflow 의 택시 소요 시간 모델로 예측한다", renderer=LineRenderer())
log = logging.getLogger("predict")
tracer = trace.get_tracer("predict")  # trace 를 켜지 않으면 아무 일도 하지 않는다

# Prometheus 가 /metrics 에서 읽어 가는 지표
PREDICTIONS = Counter("taxi_predictions_total", "예측한 횟수", ["month"])  # month 는 답한 모델의 달
SECONDS = Histogram("taxi_predict_seconds", "예측 한 번에 걸린 시간(초)")
MINUTES = Histogram("taxi_predicted_minutes", "예측한 소요 시간(분)", buckets=[4, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 40, 60])
DISTANCE = Histogram("taxi_trip_distance_miles", "요청에 담긴 거리(mile)", buckets=[0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 20, 50])


def loaded_or_503():
    """받아 둔 모델을 돌려준다. 아직 없으면 503 으로 답한다."""
    loaded = model.load()
    if loaded is None:
        raise HttpError(503, "MLflow 에 게이트를 통과한 모델이 아직 없다")
    return loaded


def info(loaded):
    """답에 함께 싣는 것 — 답한 Pod 와 쓰는 모델의 run, 달, mae."""
    return {"pod": model.POD, "run_id": loaded["run_id"], "month": loaded["month"], "mae": round(loaded["mae"], 2)}


@api.get("/model")
def get_model(request):
    """이 Pod 가 쓰는 모델이 어느 run 의 것인지 답한다."""
    loaded = loaded_or_503()
    return info(loaded) | {"loaded_at": loaded["loaded_at"]}


@api.get("/zones")
def get_zones(request):
    """고를 수 있는 출발 zone 의 번호와 이름을 답한다."""
    return model.zones(loaded_or_503())


@api.get("/predict")
def get_predict(request, zone: int, trip_distance: float, hour: int):
    """출발 zone 번호, 거리(mile), 출발 시각(0~23시)으로 소요 시간(분)을 예측하고, 입력과 답을 로그에 JSON 한 줄로 남긴다."""
    loaded = loaded_or_503()
    with SECONDS.time(), tracer.start_as_current_span("model.predict"):
        minutes, zone_avg = model.predict(loaded, zone, trip_distance, hour)
    PREDICTIONS.labels(loaded["month"]).inc()
    MINUTES.observe(minutes)
    DISTANCE.observe(trip_distance)
    # 나중에 실제 소요 시간이 오면 이 id 로 잇는다
    answer = {"id": uuid.uuid4().hex[:12], "minutes": round(minutes, 1), "zone_avg": zone_avg and round(zone_avg, 1)} | info(loaded)
    log.info(json.dumps({"t": int(time.time()), "zone": zone, "trip_distance": trip_distance, "hour": hour} | answer))
    return answer
