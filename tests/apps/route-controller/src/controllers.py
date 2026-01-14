"""Route-controller demo endpoints used in performance tests."""

from __future__ import annotations

import time
from cloudx import Response, x

from src.services.service import ApplicationService


@x.route(path="/route-controller/<url:re:.+>", methods=["post", "get", "put", "delete"])
def gateway(url: str) -> Response:
    service = ApplicationService()
    start_time = time.time()
    service_payload = service.describe()
    service_payload["requested_url"] = url
    elapsed = time.time() - start_time
    service_payload["handler_duration_seconds"] = f"{elapsed:.6f}"
    return Response(content=service_payload, status_code=200)
