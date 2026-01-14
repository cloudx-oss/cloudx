import sys
from pathlib import Path
from typing import Any

import pytest
from unittest.mock import MagicMock

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from common_di import Container, reset_container_state  # noqa: E402

from cloudx.utils.teardown import teardown, schedule_teardowns  # noqa: E402
from cloudx.asgi import LocalRequest  # noqa: E402
from cloudx.asgi import Response  # noqa: E402


@pytest.fixture(autouse=True)
def reset_container():
    container = reset_container_state()
    container.profile = None
    return container


def test_teardown_registers_and_deduplicates(reset_container):
    @teardown
    def handler(request: LocalRequest, response: Response):
        pass

    assert handler in Container().teardowns

    # Reapplying should not duplicate the handler because the container stores a set
    teardown(handler)
    teardowns = Container().teardowns
    assert teardowns.count(handler) == 1


def test_teardown_requires_two_positional_args():
    """Test that teardown raises TypeError with correct message for invalid signatures."""
    
    # Test 0 parameters
    with pytest.raises(TypeError, match="teardown function must accept exactly two positional parameters"):
        @teardown
        def invalid():
            return None
    
    # Test 1 parameter
    with pytest.raises(TypeError, match="teardown function must accept exactly two positional parameters"):
        @teardown
        def invalid_single(request: LocalRequest):
            return None
    
    # Test 3 parameters
    with pytest.raises(TypeError, match="teardown function must accept exactly two positional parameters"):
        @teardown
        def invalid_three(request: LocalRequest, response: Response, extra):
            return None
    
    # Test 4+ parameters
    with pytest.raises(TypeError, match="teardown function must accept exactly two positional parameters"):
        @teardown
        def invalid_four(request: LocalRequest, response: Response, extra1, extra2):
            return None
    
    # Test calling teardown() directly on function (not as decorator)
    def invalid_direct_call():
        return None
    
    with pytest.raises(TypeError, match="teardown function must accept exactly two positional parameters"):
        teardown(invalid_direct_call)
    
    # Test with keyword-only arguments (should still work if 2 positional)
    @teardown
    def valid_with_kwargs(request: LocalRequest, response: Response, *, extra=None):
        return None
    
    assert valid_with_kwargs in Container().teardowns
    
    # Test with default values (should still work if 2 positional)
    @teardown
    def valid_with_defaults(request: LocalRequest, response: Response = None):
        return None
    
    assert valid_with_defaults in Container().teardowns


@pytest.mark.parametrize(
    "response_content",
    [
        "simple string",
        {"key": "value"},
        [1, 2, 3],
        ("tuple", 123),
        42,
    ],
)
def test_schedule_teardowns_inline_execution(monkeypatch, response_content: Any):
    deliveries = []

    @teardown
    def collector(request: LocalRequest, response: Response):
        deliveries.append((request, response))

    is_active_mock = lambda: False
    monkeypatch.setattr("cloudx.middlewares.aws_lambda_extensions.is_async_processor_active", is_active_mock)
    monkeypatch.setattr(sys.modules["cloudx.utils.teardown"], "is_async_processor_active", is_active_mock)
    start_mock = MagicMock()
    monkeypatch.setattr("cloudx.middlewares.aws_lambda_extensions.start_async_task", start_mock)
    monkeypatch.setattr(sys.modules["cloudx.utils.teardown"], "start_async_task", start_mock)

    test_request = LocalRequest(
        method="POST",
        path="/test",
        headers={"Content-Type": "application/json"},
        body=b"",
        query_string=b"",
        scheme="https",
        server=("localhost", 443),
        path_params={},
        metadata={}
    )
    test_response = Response(content=response_content)
    
    schedule_teardowns(Container().teardowns, test_request, test_response, request_id=None)

    assert len(deliveries) == 1
    req, resp = deliveries[0]
    assert req == test_request
    assert resp.content == response_content
    start_mock.assert_not_called()


def test_schedule_teardowns_sidecar_execution(monkeypatch):
    deliveries = []

    @teardown
    def collector(request: LocalRequest, response: Response):
        deliveries.append((request, response))

    request_id = "abc-123"
    test_request = LocalRequest(
        method="POST",
        path="/test",
        headers={"Content-Type": "application/json"},
        body=b"",
        query_string=b"",
        scheme="https",
        server=("localhost", 443),
        path_params={},
        metadata={}
    )
    test_response = Response(content={"status": "ok"})

    is_active_mock = lambda: True
    monkeypatch.setattr("cloudx.middlewares.aws_lambda_extensions.is_async_processor_active", is_active_mock)
    monkeypatch.setattr(sys.modules["cloudx.utils.teardown"], "is_async_processor_active", is_active_mock)
    start_mock = MagicMock()
    monkeypatch.setattr("cloudx.middlewares.aws_lambda_extensions.start_async_task", start_mock)
    monkeypatch.setattr(sys.modules["cloudx.utils.teardown"], "start_async_task", start_mock)

    schedule_teardowns(Container().teardowns, test_request, test_response, request_id=request_id)

    start_mock.assert_called_once()
    async_callable, async_payload = start_mock.call_args[0]
    kwargs = start_mock.call_args[1]
    assert async_payload == (test_request, test_response)
    assert kwargs["request_id"] == request_id
    assert not deliveries  # not executed yet

    # Simulate the Lambda extension invoking the scheduled callback
    async_callable(async_payload)
    assert len(deliveries) == 1
    req, resp = deliveries[0]
    assert req == test_request
    assert resp.content == {"status": "ok"}


def test_schedule_teardowns_multiple_handlers(monkeypatch):
    order = []

    @teardown
    def first(request: LocalRequest, response: Response):
        order.append(("first", request, response))

    @teardown
    def second(request: LocalRequest, response: Response):
        order.append(("second", request, response))

    is_active_mock = lambda: False
    monkeypatch.setattr("cloudx.middlewares.aws_lambda_extensions.is_async_processor_active", is_active_mock)
    monkeypatch.setattr(sys.modules["cloudx.utils.teardown"], "is_async_processor_active", is_active_mock)

    test_request = LocalRequest(
        method="POST",
        path="/test",
        headers={},
        body=b"",
        query_string=b"",
        scheme="https",
        server=("localhost", 443),
        path_params={},
        metadata={}
    )
    test_response = Response(content="done")
    
    schedule_teardowns(Container().teardowns, test_request, test_response, request_id=None)

    assert len(order) == 2
    assert set((name, req, resp) for name, req, resp in order) == {
        ("first", test_request, test_response),
        ("second", test_request, test_response)
    }
