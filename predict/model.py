"""MLflow 에서 게이트를 통과한 가장 새 모델을 받아 두고, 그 모델로 소요 시간을 예측한다."""
import csv
import os
import socket
import threading
from datetime import datetime, timezone
from pathlib import Path

import joblib
import mlflow
import pandas as pd
from opentelemetry import trace

POD = socket.gethostname()
MONTH = os.environ.get("MODEL_MONTH")  # 적으면 그달의 모델만 쓴다(예: 2020-02)
FEATURES = ["trip_distance", "hour", "zone_avg"]  # train.py 의 X 와 같은 차례
tracer = trace.get_tracer("predict")
_lock = threading.Lock()
_loaded = None


def find_run():
    """게이트를 통과하고 model.joblib 이 있는 run 가운데 달이 가장 새 것(MODEL_MONTH 가 있으면 그달 것)을 돌려준다. 없으면 None."""
    client = mlflow.MlflowClient()
    experiment = client.get_experiment_by_name("taxi")
    if experiment is None:
        return None
    runs = client.search_runs(
        [experiment.experiment_id],
        filter_string="tags.gate = 'pass'" + (f" and params.month = '{MONTH}'" if MONTH else ""),
        order_by=["params.month DESC", "attributes.start_time DESC"],
        max_results=20,
    )
    for run in runs:
        if any(f.path == "model.joblib" for f in client.list_artifacts(run.info.run_id)):
            return run
    return None


def load():
    """모델을 한 번만 받아 메모리에 둔다. 받을 모델이 아직 없으면 None 을 돌려준다."""
    global _loaded
    with _lock:
        if _loaded is None:
            run = find_run()
            if run is None:
                return None
            path = mlflow.artifacts.download_artifacts(run_id=run.info.run_id, artifact_path="model.joblib")
            with tracer.start_as_current_span("model.load"):
                bundle = joblib.load(path)
            _loaded = bundle | {
                "run_id": run.info.run_id,
                "month": run.data.params["month"],
                "mae": run.data.metrics["mae"],
                "loaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
        return _loaded


def predict(loaded, zone: int, trip_distance: float, hour: int):
    """출발 zone, 거리(mile), 출발 시각(시)으로 소요 시간(분)과 그때 쓴 zone_avg 를 돌려준다."""
    zone_avg = loaded["zone_avg"].get(zone)  # 처음 보는 zone 이면 None — 모델이 빈 값으로 받는다
    X = pd.DataFrame([[trip_distance, hour, zone_avg]], columns=FEATURES, dtype=float)
    return float(loaded["model"].predict(X)[0]), zone_avg


def zones(loaded):
    """모델이 평균을 아는 zone 의 번호와 이름을 번호 차례로 돌려준다."""
    with open(Path(__file__).with_name("zones.csv"), newline="") as f:
        names = {int(r["LocationID"]): f'{r["Borough"]} / {r["Zone"]}' for r in csv.DictReader(f)}
    return [{"id": z, "name": names.get(z, str(z))} for z in sorted(loaded["zone_avg"])]
