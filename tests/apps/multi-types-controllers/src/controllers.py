"""Multi-type controller demo used in performance harness tests."""

from __future__ import annotations

from typing import Iterable, List

from cloudx import Response, request, x

from src.services.service import MultiTypeService

HTTP_ROUTE_IDS: List[str] = [f"multi-route-{index}" for index in range(1, 11)]
SQS_QUEUE_NAMES: List[str] = [f"multi-queue-{index}" for index in range(1, 11)]
DYNAMODB_TABLE_NAMES: List[str] = [f"multi-table-{index}" for index in range(1, 11)]


def _register_http_route(route_id: str) -> None:
    @x.get(f"/multi-types/http/{route_id}")
    def http_handler() -> Response:  # type: ignore[misc]
        service = MultiTypeService()
        payload = service.describe(category="http-route", identifier=route_id)
        return Response(content=payload, status_code=200)


def _extract_message_ids(records: Iterable[object]) -> List[str]:
    message_ids: List[str] = []
    for record in records:
        if isinstance(record, dict):
            message_id = record.get("messageId")
        else:
            message_id = getattr(record, "message_id", None)
        if message_id:
            message_ids.append(str(message_id))
    return message_ids


def _register_sqs_handler(queue_name: str) -> None:
    @x.aws.on_sqs(names=queue_name)
    def sqs_handler():  # type: ignore[misc]
        service = MultiTypeService()
        records = getattr(request, "records", ()) or ()
        message_ids = _extract_message_ids(records)
        return service.describe(
            category="sqs-queue",
            identifier=queue_name,
            message_ids=message_ids,
        )


def _register_dynamodb_handler(table_name: str) -> None:
    @x.aws.on_dynamoDB_stream(tables=table_name, events=["INSERT", "MODIFY", "REMOVE"])
    def dynamodb_handler():  # type: ignore[misc]
        service = MultiTypeService()
        metadata = getattr(request, "metadata", {}) or {}
        event_hint = metadata.get("eventName") or metadata.get("event_name")
        return service.describe(
            category="dynamodb-stream",
            identifier=table_name,
            event_name=event_hint,
        )


for route in HTTP_ROUTE_IDS:
    _register_http_route(route)

for queue in SQS_QUEUE_NAMES:
    _register_sqs_handler(queue)

for table in DYNAMODB_TABLE_NAMES:
    _register_dynamodb_handler(table)
