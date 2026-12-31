# taxi-web

NYC 그린 택시의 소요 시간(분)을 예측해 주는 작은 웹 서비스다.
「AI Campus MLOps」 과정의 「Kubernetes 기반 ML 워크로드 관리」 교안에서 이미지로 빌드해 cluster 에 띄운다.
Django 와 django-ninja 로 만들었고, 교안에서는 코드를 고치지 않는다.

## 하는 일

- 뜰 때 MLflow 서버(`MLFLOW_TRACKING_URI`)의 실험 `taxi` 에서 tag `gate=pass` 인 run 가운데 달이 가장 새 것을 찾아, 그 run 의 artifact `model.joblib` 을 받아 둔다
- `model.joblib` 은 [aws-taxi-lab](https://github.com/itda-camp/aws-taxi-lab) 의 `train.py` 가 남긴 것이다. 모델과, zone 마다 가장 새 `zone_avg` 가 함께 들어 있다
- 받아 둔 모델로 예측한다. 새 달을 학습한 뒤에는 서비스를 다시 띄워야 새 모델을 쓴다
- 환경 변수 `MODEL_MONTH`(예: `2020-02`)를 적으면 그달의 모델만 쓴다
- 환경 변수 `OTEL_EXPORTER_OTLP_ENDPOINT` 를 적으면 요청의 trace 를 그 주소로 보낸다. 적지 않으면 보내지 않는다

| 주소 | 하는 일 |
| --- | --- |
| `GET /` | 예측 화면 |
| `GET /api/predict?zone=74&trip_distance=2.5&hour=18` | 출발 zone 번호, 거리(mile), 출발 시각(0~23시)으로 소요 시간(분)을 답한다. 입력과 답을 로그에 JSON 한 줄로 남긴다. 답의 `id` 는 예측마다 다르다 |
| `GET /api/model` | 이 Pod 가 쓰는 모델의 run, 달, mae |
| `GET /api/zones` | 고를 수 있는 출발 zone 의 번호와 이름 |
| `GET /healthz` | 모델을 받아 뒀으면 200, 아직이면 503 (readinessProbe 용) |
| `GET /metrics` | Prometheus 가 읽어 갈 지표. 답한 요청 수와 걸린 시간, 예측한 횟수, 걸린 시간, 예측한 소요 시간, 요청에 담긴 거리 |

## 빌드

```console
docker build -t taxi-web:1 .
```

## 내 PC 에서 띄우기

```console
uv sync
MLFLOW_TRACKING_URI=http://127.0.0.1:5500 uv run gunicorn config.wsgi --bind 127.0.0.1:8000 --threads 8
```

`predict/zones.csv` 는 NYC TLC 가 공개한 [Taxi Zone Lookup Table](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) 이다.
