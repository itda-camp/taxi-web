"""/api/ 로 온 요청을 모두 센다. 422, 503 처럼 예측하지 못한 요청도 남는다."""
import time

from prometheus_client import Counter, Histogram

REQUESTS = Counter("taxi_requests_total", "답한 요청 수", ["status"])
REQUEST_SECONDS = Histogram("taxi_request_seconds", "요청 하나에 답하는 데 걸린 시간(초)")


def count_requests(get_response):
    """요청마다 상태 코드와 걸린 시간을 지표에 남긴다."""

    def middleware(request):
        if not request.path.startswith("/api/"):
            return get_response(request)
        began = time.perf_counter()
        response = get_response(request)
        REQUESTS.labels(response.status_code).inc()
        REQUEST_SECONDS.observe(time.perf_counter() - began)
        return response

    return middleware
