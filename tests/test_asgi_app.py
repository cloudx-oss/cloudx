import os
import json
import gzip
import pytest
import asyncio
import tempfile
from unittest.mock import patch, MagicMock
from httpx import AsyncClient, ASGITransport
from urllib.parse import urlparse, parse_qs
from decimal import Decimal
from cloudx import request, Response
from tests.aws_events import load_event

def create_mock_service_file(directory, filename, content):
    """Helper to create a mock service file."""
    file_path = os.path.join(directory, filename)
    with open(file_path, "w") as f:
        f.write(content)
    return file_path

@pytest.fixture
def temp_service_directory():
    """Fixture to create a temporary service directory."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create mock service files
        create_mock_service_file(temp_dir, "service_a.py", "def handler(): return 'Service A'")
        create_mock_service_file(temp_dir, "service_b.py", "def handler(): return 'Service B'")
        yield temp_dir

async def asgi_handler(asgi_app, handler_type, method, path, headers = None, body = None, query_string = None):
    async def asgi(method, path, headers = None, body = None):
        transport = ASGITransport(app=asgi_app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            if isinstance(body, bytes):
                content = body
            else:
                content = json.dumps(body) if isinstance(body, (dict, list)) else str(body)
            client_response = await client.request(method=method, url=f"/{path}", content=content, headers=headers)
            response = Response(content=client_response.content, 
                                status_code=client_response.status_code, 
                                headers=dict(client_response.headers),
                                content_type=dict(client_response.headers).get("content-type", None))

        if response.content_type.startswith("application/json"):
            response_body = response.json
        elif response.content_type.startswith("text/"):
            response_body = response.text
        elif response.content_type == "application/octet-stream":
            response_body = response.body 
        elif response.body == "":
            response_body = None
        else:
            raise ValueError(f"Unhandled content type: {response.content_type}")    
        
        return {"status": response.status_code, "body": response_body, "headers": response.headers}
        
    def apigateway_v1(method, path, headers = None, body = None, query_params = None):
        event = load_event("api_gateway_v1_event")
        event["httpMethod"] = method
        event["pathParameters"]["proxy"] = path
        event["body"] = body
        if headers is not None: event["headers"] = headers 
        if query_params is not None: event["queryStringParameters"] = query_params
        context = {}
        response = asgi_app.aws_lambda_handler(event, context)
        
        if response["headers"]["content-type"].startswith("application/json"):
            response_body = json.loads(response["body"])
        elif response["headers"]["content-type"].startswith("text/"):
            response_body = response["body"]
        elif response["headers"]["content-type"] == "application/octet-stream":
            try:
                response_body = response["body"].encode()  
            except AttributeError:
                response_body = response["body"]
        elif response["headers"]["content-type"] == "":
            response_body = None
        
        return {"status": response["statusCode"], "body": response_body, "headers": response["headers"]}
        
    def apigateway_v2(method, path, headers = None, body = None, query_params = None):
        event = load_event("api_gateway_v2_event")
        event["requestContext"]["http"]["method"] = method
        event["requestContext"]["http"]["path"] = path
        event["body"] = body
        if headers is not None: event["headers"] = headers 
        if query_params is not None: event["queryStringParameters"] = query_params
        context = {}
        response = asgi_app.aws_lambda_handler(event, context)
        
        if response["headers"]["content-type"].startswith("application/json"):
            response_body = json.loads(response["body"])
        elif response["headers"]["content-type"].startswith("text/"):
            response_body = response["body"]
        elif response["headers"]["content-type"] == "application/octet-stream":
            try:
                response_body = response["body"].encode()  
            except AttributeError:
                response_body = response["body"]
        elif response["headers"]["content-type"] == "":
            response_body = None
        
        return {"status": response["statusCode"], "body": response_body, "headers": response["headers"]}
        
    parsed_url = urlparse(path)
    query_params = parse_qs(parsed_url.query)
    query_params = {k: v[0] if len(v) == 1 else v for k, v in query_params.items()}
    clear_path = parsed_url.path
    if handler_type == "asgi":
        return await asgi(method=method, path=path, headers=headers, body=body)         
    elif handler_type == "lambda_v1":
        loop = asyncio.get_running_loop()  # Get current loop
        return await loop.run_in_executor(None, lambda: apigateway_v1(method=method, path=clear_path, headers=headers, body=body, query_params=query_params))
    elif handler_type == "lambda_v2":
        loop = asyncio.get_running_loop()  # Get current loop
        return await loop.run_in_executor(None, lambda: apigateway_v2(method=method, path=clear_path, headers=headers, body=body, query_params=query_params))


@pytest.mark.parametrize(
    "handler_type,                 handler_response,                                  is_async", [
    #----------------------------------------------------------------------------------------#
    ("asgi",        "simple string",                                                    True),
    ("asgi",        {"key": "value", "nested": {"key2": "value2"}},                     True), 
    ("asgi",        [1, 2, 3],                                                          True), 
    ("asgi",        b"binary data",                                                     True), 
    ("asgi",        True,                                                               True), 
    ("asgi",        None,                                                               True),
    ("asgi",        5,                                                                  True), 
    ("asgi",        1.2,                                                                True), 
    ("asgi",        Decimal("0.2"),                                                     True),
    ("asgi",        Response(content="simple string"),                                  True), 
    ("asgi",        Response(content={"key": "value", "nested": {"key2": "value2"}}),   True),
    ("asgi",        Response(content=[1, 2, 3]),                                        True), 
    ("asgi",        Response(content=b"binary data"),                                   True), 
    ("asgi",        Response(content=True),                                             True), 
    ("asgi",        Response(content=None),                                             True), 
    ("asgi",        Response(content=5),                                                True), 
    ("asgi",        Response(content=1.2),                                              True), 
    ("asgi",        Response(Decimal("0.2")),                                           True),
    ("lambda_v1",   "simple string",                                                    True), 
    ("lambda_v1",   {"key": "value", "nested": {"key2": "value2"}},                     True), 
    ("lambda_v1",   [1, 2, 3],                                                          True), 
    ("lambda_v1",   b"binary data",                                                     True), 
    ("lambda_v1",   True,                                                               True), 
    ("lambda_v1",   None,                                                               True), 
    ("lambda_v1",   5,                                                                  True), 
    ("lambda_v1",   1.2,                                                                True), 
    ("lambda_v1",   Decimal("0.2"),                                                     True),
    ("lambda_v1",   Response(content="simple string"),                                  True), 
    ("lambda_v1",   Response(content={"key": "value", "nested": {"key2": "value2"}}),   True),
    ("lambda_v1",   Response(content=[1, 2, 3]),                                        True), 
    ("lambda_v1",   Response(content=b"binary data"),                                   True), 
    ("lambda_v1",   Response(content=True),                                             True),
    ("lambda_v1",   Response(content=None),                                             True), 
    ("lambda_v1",   Response(content=5),                                                True),
    ("lambda_v1",   Response(content=1.2),                                              True), 
    ("lambda_v1",   Response(Decimal("0.2")),                                           True),
    ("lambda_v2",   "simple string",                                                    True), 
    ("lambda_v2",   {"key": "value", "nested": {"key2": "value2"}},                     True), 
    ("lambda_v2",   [1, 2, 3],                                                          True), 
    ("lambda_v2",   b"binary data",                                                     True), 
    ("lambda_v2",   True,                                                               True), 
    ("lambda_v2",   None,                                                               True), 
    ("lambda_v2",   5,                                                                  True), 
    ("lambda_v2",   1.2,                                                                True), 
    ("lambda_v2",   Decimal("0.2"),                                                     True),
    ("lambda_v2",   Response(content="simple string"),                                  True), 
    ("lambda_v2",   Response(content={"key": "value", "nested": {"key2": "value2"}}),   True),
    ("lambda_v2",   Response(content=[1, 2, 3]),                                        True), 
    ("lambda_v2",   Response(content=b"binary data"),                                   True), 
    ("lambda_v2",   Response(content=None),                                             True), 
    ("lambda_v2",   Response(content=5),                                                True),
    ("lambda_v2",   Response(content=1.2),                                              True), 
    ("lambda_v2",   Response(Decimal("0.2")),                                           True),
    #----------------------------------------------------------------------------------------#
    ("asgi",        "simple string",                                                    False),
    ("asgi",        {"key": "value", "nested": {"key2": "value2"}},                     False), 
    ("asgi",        [1, 2, 3],                                                          False), 
    ("asgi",        b"binary data",                                                     False), 
    ("asgi",        True,                                                               False), 
    ("asgi",        None,                                                               False),
    ("asgi",        5,                                                                  False), 
    ("asgi",        1.2,                                                                False), 
    ("asgi",        Decimal("0.2"),                                                     False),
    ("asgi",        Response(content="simple string"),                                  False), 
    ("asgi",        Response(content={"key": "value", "nested": {"key2": "value2"}}),   False),
    ("asgi",        Response(content=[1, 2, 3]),                                        False), 
    ("asgi",        Response(content=b"binary data"),                                   False), 
    ("asgi",        Response(content=True),                                             False), 
    ("asgi",        Response(content=None),                                             False), 
    ("asgi",        Response(content=5),                                                True), 
    ("asgi",        Response(content=1.2),                                              False), 
    ("asgi",        Response(Decimal("0.2")),                                           False),
    ("lambda_v1",   "simple string",                                                    False), 
    ("lambda_v1",   {"key": "value", "nested": {"key2": "value2"}},                     False), 
    ("lambda_v1",   [1, 2, 3],                                                          False), 
    ("lambda_v1",   b"binary data",                                                     False), 
    ("lambda_v1",   True,                                                               False), 
    ("lambda_v1",   None,                                                               False), 
    ("lambda_v1",   5,                                                                  False), 
    ("lambda_v1",   1.2,                                                                True), 
    ("lambda_v1", Decimal("0.2"),                                                       False),
    ("lambda_v1",   Response(content="simple string"),                                  False), 
    ("lambda_v1",   Response(content={"key": "value", "nested": {"key2": "value2"}}),   False),
    ("lambda_v1",   Response(content=[1, 2, 3]),                                        False), 
    ("lambda_v1",   Response(content=b"binary data"),                                   False), 
    ("lambda_v1",   Response(content=True),                                             False),
    ("lambda_v1",   Response(content=None),                                             False), 
    ("lambda_v1",   Response(content=5),                                                False),
    ("lambda_v1",   Response(content=1.2),                                              False), 
    ("lambda_v1",   Response(Decimal("0.2")),                                           False),
    ("lambda_v2",   "simple string",                                                    False), 
    ("lambda_v2",   {"key": "value", "nested": {"key2": "value2"}},                     False), 
    ("lambda_v2",   [1, 2, 3],                                                          False), 
    ("lambda_v2",   b"binary data",                                                     False), 
    ("lambda_v2",   True,                                                               False), 
    ("lambda_v2",   None,                                                               False), 
    ("lambda_v2",   5,                                                                  False), 
    ("lambda_v2",   1.2,                                                                False), 
    ("lambda_v2",   Decimal("0.2"),                                                     False),
    ("lambda_v2",   Response(content="simple string"),                                  False), 
    ("lambda_v2",   Response(content={"key": "value", "nested": {"key2": "value2"}}),   False),
    ("lambda_v2",   Response(content=[1, 2, 3]),                                        False), 
    ("lambda_v2",   Response(content=b"binary data"),                                   False), 
    ("lambda_v2",   Response(content=None),                                             False), 
    ("lambda_v2",   Response(content=5),                                                False),
    ("lambda_v2",   Response(content=1.2),                                              False), 
    ("lambda_v2",   Response(Decimal("0.2")),                                           False),
    ])
async def test_response_values(handler_type, app, handler_response, is_async):
    """Test different response values for various handler types."""
    if is_async:
        @app.route("/response/", methods=["GET"])
        async def test_handler():
            return handler_response
    else:
        @app.route("/response/", methods=["GET"])
        def test_handler():
            return handler_response
    
    response = await asgi_handler(app, handler_type, "GET", "response/")
    
    assert response["status"] == 200
    if isinstance(handler_response, Response):
        if isinstance(handler_response._content, Decimal):
            expected_response = float(handler_response._content)
        else:
            expected_response = handler_response._content
        assert response["body"] == expected_response
    else:
        if isinstance(handler_response, Decimal):
            expected_response = float(handler_response)
        else:
            expected_response = handler_response
        assert response["body"] == expected_response
    
@pytest.mark.parametrize(
    "handler_type,          handler_request,                         is_async", [
    #------------------------------------------------------------------------#
    ("asgi",        "simple string",                                    True), 
    ("asgi",        {"key": "value", "nested": {"key2": "value2"}},     True), 
    ("asgi",        [1, 2, 3],                                          True),
    ("asgi",        b"binary data",                                     True), 
    ("asgi",        True,                                               True), 
    ("asgi",        None,                                               True), 
    ("asgi",        5,                                                  True), 
    ("asgi",        1.2,                                                True),
    ("lambda_v1",   "simple string",                                    True), 
    ("lambda_v1",   {"key": "value", "nested": {"key2": "value2"}},     True), 
    ("lambda_v1",   [1, 2, 3],                                          True),
    ("lambda_v1",   b"binary data",                                     True), 
    ("lambda_v1",   True,                                               True), 
    ("lambda_v1",   None,                                               True), 
    ("lambda_v1",   5,                                                  True), 
    ("lambda_v1",   1.2,                                                True),
    ("lambda_v2",   "simple string",                                    True), 
    ("lambda_v2",   {"key": "value", "nested": {"key2": "value2"}},     True), 
    ("lambda_v2",   [1, 2, 3],                                          True),
    ("lambda_v2",   b"binary data",                                     True), 
    ("lambda_v2",   True,                                               True), 
    ("lambda_v2",   None,                                               True), 
    ("lambda_v2",   5,                                                  True), 
    ("lambda_v2",   1.2,                                                True),
    #------------------------------------------------------------------------#
    ("asgi",        "simple string",                                    False), 
    ("asgi",        {"key": "value", "nested": {"key2": "value2"}},     False), 
    ("asgi",        [1, 2, 3],                                          False),
    ("asgi",        b"binary data",                                     False), 
    ("asgi",        True,                                               False), 
    ("asgi",        None,                                               False), 
    ("asgi",        5,                                                  False), 
    ("asgi",        1.2,                                                False),
    ("lambda_v1",   "simple string",                                    False), 
    ("lambda_v1",   {"key": "value", "nested": {"key2": "value2"}},     False), 
    ("lambda_v1",   [1, 2, 3],                                          False),
    ("lambda_v1",   b"binary data",                                     False), 
    ("lambda_v1",   True,                                               False), 
    ("lambda_v1",   None,                                               False), 
    ("lambda_v1",   5,                                                  False), 
    ("lambda_v1",   1.2,                                                False),
    ("lambda_v2",   "simple string",                                    False), 
    ("lambda_v2",   {"key": "value", "nested": {"key2": "value2"}},     False), 
    ("lambda_v2",   [1, 2, 3],                                          False),
    ("lambda_v2",   b"binary data",                                     False), 
    ("lambda_v2",   True,                                               False), 
    ("lambda_v2",   None,                                               False), 
    ("lambda_v2",   5,                                                  False), 
    ("lambda_v2",   1.2,                                                False),
    ])
async def test_request_values(handler_type, app, handler_request, is_async):
    """Test different request values for various handler types."""
    if is_async:
        @app.route("/request/", methods=["POST"])
        async def test_handler():
            if isinstance(handler_request, (dict, list)):
                assert request.json == handler_request
            elif isinstance(handler_request, bytes):
                assert request.body == handler_request
            elif handler_request is None: 
                if handler_type == "asgi":
                    assert request.body == b"None" # for httpx
                else:
                    assert request.body == b""
            else:
                assert request.text == str(handler_request)
            return True
    else:
        @app.route("/request/", methods=["POST"])
        def test_handler():
            if isinstance(handler_request, (dict, list)):
                assert request.json == handler_request
            elif isinstance(handler_request, bytes):
                assert request.body == handler_request
            elif handler_request is None: 
                if handler_type == "asgi":
                    assert request.body == b"None" # for httpx
                else:
                    assert request.body == b""
            else:
                assert request.text == str(handler_request)
            return True
    response = await asgi_handler(app, handler_type, method="POST", path="request/", body=handler_request)

    assert response["status"] == 200
    assert response["body"] == True

@pytest.mark.parametrize(
    "handler_type,     encoding,                             payload", [
    #----------------------------------------------------------------------------------------------#
    ("asgi",            "gzip",         "simple string"), 
    ("asgi",            "gzip",         json.dumps({"key": "value", "nested": {"key2": "value2"}})),
    ("lambda_v1",       "gzip",         "simple string"), 
    ("lambda_v1",       "gzip",         json.dumps({"key": "value", "nested": {"key2": "value2"}})),
    ("lambda_v2",       "gzip",         "simple string"), 
    ("lambda_v2",       "gzip",         json.dumps({"key": "value", "nested": {"key2": "value2"}})),
    ])
async def test_compressed_request(handler_type, app, encoding, payload):
    """Test compressed request payloads."""
    @app.route("/encoded/", methods=["POST"])
    async def test_handler():
        if request.headers.get("content-encoding", "None") == "gzip":
            decompressed_data = gzip.decompress(request.body).decode("utf-8")
            assert decompressed_data == payload
        return True

    compressed_data = gzip.compress(payload.encode("utf-8"))    
    
    response = await asgi_handler(app, handler_type, method="POST", path="encoded/", body=compressed_data, headers={"Accept": "*/*","Accept-Encoding": "gzip, compress, deflate, br",
            "Content-Encoding": encoding})

    assert response["status"] == 200
    assert response["body"] == True

@pytest.mark.parametrize(
    "handler_type,                          payload,                                                           encoded_response", [
    #----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------#
    ("asgi",            "simple string",                                                b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00"), 
    ("asgi",            json.dumps({"key": "value", "nested": {"key2": "value2"}}),     b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00"),
    ("asgi",            "simple string",                                                Response(content=b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00")), 
    ("asgi",            json.dumps({"key": "value", "nested": {"key2": "value2"}}),     Response(content=b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00")),
    ("lambda_v1",       "simple string",                                                b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00"), 
    ("lambda_v1",       json.dumps({"key": "value", "nested": {"key2": "value2"}}),     b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00"),
    ("lambda_v1",       "simple string",                                                Response(content=b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00")), 
    ("lambda_v1",       json.dumps({"key": "value", "nested": {"key2": "value2"}}),     Response(content=b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00")),
    ("lambda_v2",       "simple string",                                                b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00"), 
    ("lambda_v2",       json.dumps({"key": "value", "nested": {"key2": "value2"}}),     b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00"),
    ("lambda_v2",       "simple string",                                                Response(content=b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00")), 
    ("lambda_v2",       json.dumps({"key": "value", "nested": {"key2": "value2"}}),     Response(content=b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00")),
    ])
async def test_compressed_response(handler_type, app, payload, encoded_response):
    """Test compressed response payloads."""
    @app.route("/encoded/", methods=["POST"])
    async def test_handler():
        return encoded_response

    response = await asgi_handler(app, handler_type, method="POST", path="encoded/")
    
    assert response["status"] == 200
    decompressed_data = gzip.decompress(response["body"]).decode("utf-8")
    assert decompressed_data == payload

@pytest.mark.parametrize(
    "handler_type,      method,           is_async", [
    #--------------------------------------------------------#
    ("asgi",                 "GET",                     True), 
    ("asgi",                 "POST",                    True), 
    ("asgi",                 "PUT",                     True), 
    ("asgi",                 "DELETE",                  True), 
    ("asgi",                 "PATCH",                   True), 
    ("asgi",                 "OPTIONS",                 True), 
    ("asgi",                 ["GET", "POST"],           True),  # Testing array of methods
    ("asgi",                 "GeT",                     True),  # Testing capital mix of methods
    ("asgi",                 "GET1",                    True),  # Testing unknown method
    ("asgi",                 ["GET1", "POST"],          True),  # Testing array of methods
    ("asgi",                 "GET ",                    True),  # Testing method with trailing space
    ("asgi",                 "PO$T",                    True),  # Testing method with special character
    ("asgi",                 "UNKNOWNMETHOD",           True),  # Testing completely unknown method name
    ("asgi",                 None,                      True),  # Testing None method (Not supported)
    ("asgi",                 ["Get", None, "POST"],     True),  # Testing None in array of methods
    ("asgi",                 ["Get", "GET1", "POST"],   True),  # Testing unknown method in array of methods
    ("asgi",                 "HEAD",                    True),  # Method that shouldn"t have body
    ("asgi",                 [],                        True),  # Testing empty array of methods
    ("asgi",                 ["Get", [], "POST"],       True),  # Testing empty array in array of methods
    ("asgi",                 ["Get", 1, "POST"],        True),  # Testing number in array of methods
    ("lambda_v1",            "GET",                     True), 
    ("lambda_v1",            "POST",                    True), 
    ("lambda_v1",            "PUT",                     True), 
    ("lambda_v1",            "DELETE",                  True), 
    ("lambda_v1",            "PATCH",                   True), 
    ("lambda_v1",            "OPTIONS",                 True), 
    ("lambda_v1",            ["GET", "POST"],           True),  # Testing array of methods
    ("lambda_v1",            "GeT",                     True),  # Testing capital mix of methods
    ("lambda_v1",            "GET1",                    True),  # Testing unknown method
    ("lambda_v1",            ["GET1", "POST"],          True),  # Testing array of methods
    ("lambda_v1",            "GET ",                    True),  # Testing method with trailing space
    ("lambda_v1",            "PO$T",                    True),  # Testing method with special character
    ("lambda_v1",            "UNKNOWNMETHOD",           True),  # Testing completely unknown method name
    ("lambda_v1",            None,                      True),  # Testing None method (Not supported)
    ("lambda_v1",            ["Get", None, "POST"],     True),  # Testing None in array of methods
    ("lambda_v1",            ["Get", "GET1", "POST"],   True),  # Testing unknown method in array of methods
    ("lambda_v1",            "HEAD",                    True),  # Method that shouldn"t have body
    ("lambda_v1",            [],                        True),  # Testing empty array of methods
    ("lambda_v1",            ["Get", [], "POST"],       True),  # Testing empty array in array of methods
    ("lambda_v1",            ["Get", 1, "POST"],        True),  # Testing number in array of methods
    ("lambda_v2",            "GET",                     True), 
    ("lambda_v2",            "POST",                    True), 
    ("lambda_v2",            "PUT",                     True), 
    ("lambda_v2",            "DELETE",                  True), 
    ("lambda_v2",            "PATCH",                   True), 
    ("lambda_v2",            "OPTIONS",                 True), 
    ("lambda_v2",            ["GET", "POST"],           True),  # Testing array of methods
    ("lambda_v2",            "GeT",                     True),  # Testing capital mix of methods
    ("lambda_v2",            "GET1",                    True),  # Testing unknown method
    ("lambda_v2",            ["GET1", "POST"],          True),  # Testing array of methods
    ("lambda_v2",            "GET ",                    True),  # Testing method with trailing space
    ("lambda_v2",            "PO$T",                    True),  # Testing method with special character
    ("lambda_v2",            "UNKNOWNMETHOD",           True),  # Testing completely unknown method name
    ("lambda_v2",            None,                      True),  # Testing None method (Not supported)
    ("lambda_v2",            ["Get", None, "POST"],     True),  # Testing None in array of methods
    ("lambda_v2",            ["Get", "GET1", "POST"],   True),  # Testing unknown method in array of methods
    ("lambda_v2",            "HEAD",                    True),  # Method that shouldn"t have body
    ("lambda_v2",            [],                        True),  # Testing empty array of methods
    ("lambda_v2",            ["Get", [], "POST"],       True),  # Testing empty array in array of methods
    ("lambda_v2",            ["Get", 1, "POST"],        True),  # Testing number in array of methods
    #--------------------------------------------------------#
    ("asgi",                 "GET",                     False), 
    ("asgi",                 "POST",                    False), 
    ("asgi",                 "PUT",                     False), 
    ("asgi",                 "DELETE",                  False), 
    ("asgi",                 "PATCH",                   False), 
    ("asgi",                 "OPTIONS",                 False), 
    ("asgi",                 ["GET", "POST"],           False),  # Testing array of methods
    ("asgi",                 "GeT",                     False),  # Testing capital mix of methods
    ("asgi",                 "GET1",                    False),  # Testing unknown method
    ("asgi",                 ["GET1", "POST"],          False),  # Testing array of methods
    ("asgi",                 "GET ",                    False),  # Testing method with trailing space
    ("asgi",                 "PO$T",                    False),  # Testing method with special character
    ("asgi",                 "UNKNOWNMETHOD",           False),  # Testing completely unknown method name
    ("asgi",                 None,                      False),  # Testing None method (Not supported)
    ("asgi",                 ["Get", None, "POST"],     False),  # Testing None in array of methods
    ("asgi",                 ["Get", "GET1", "POST"],   False),  # Testing unknown method in array of methods
    ("asgi",                 "HEAD",                    False),  # Method that shouldn"t have body
    ("asgi",                 [],                        False),  # Testing empty array of methods
    ("asgi",                 ["Get", [], "POST"],       False),  # Testing empty array in array of methods
    ("asgi",                 ["Get", 1, "POST"],        False),  # Testing number in array of methods
    ("lambda_v1",            "GET",                     False), 
    ("lambda_v1",            "POST",                    False), 
    ("lambda_v1",            "PUT",                     False), 
    ("lambda_v1",            "DELETE",                  False), 
    ("lambda_v1",            "PATCH",                   False), 
    ("lambda_v1",            "OPTIONS",                 False), 
    ("lambda_v1",            ["GET", "POST"],           False),  # Testing array of methods
    ("lambda_v1",            "GeT",                     False),  # Testing capital mix of methods
    ("lambda_v1",            "GET1",                    False),  # Testing unknown method
    ("lambda_v1",            ["GET1", "POST"],          False),  # Testing array of methods
    ("lambda_v1",            "GET ",                    False),  # Testing method with trailing space
    ("lambda_v1",            "PO$T",                    False),  # Testing method with special character
    ("lambda_v1",            "UNKNOWNMETHOD",           False),  # Testing completely unknown method name
    ("lambda_v1",            None,                      False),  # Testing None method (Not supported)
    ("lambda_v1",            ["Get", None, "POST"],     False),  # Testing None in array of methods
    ("lambda_v1",            ["Get", "GET1", "POST"],   False),  # Testing unknown method in array of methods
    ("lambda_v1",            "HEAD",                    False),  # Method that shouldn"t have body
    ("lambda_v1",            [],                        False),  # Testing empty array of methods
    ("lambda_v1",            ["Get", [], "POST"],       False),  # Testing empty array in array of methods
    ("lambda_v1",            ["Get", 1, "POST"],        False),  # Testing number in array of methods
    ("lambda_v2",            "GET",                     False), 
    ("lambda_v2",            "POST",                    False), 
    ("lambda_v2",            "PUT",                     False), 
    ("lambda_v2",            "DELETE",                  False), 
    ("lambda_v2",            "PATCH",                   False), 
    ("lambda_v2",            "OPTIONS",                 False), 
    ("lambda_v2",            ["GET", "POST"],           False),  # Testing array of methods
    ("lambda_v2",            "GeT",                     False),  # Testing capital mix of methods
    ("lambda_v2",            "GET1",                    False),  # Testing unknown method
    ("lambda_v2",            ["GET1", "POST"],          False),  # Testing array of methods
    ("lambda_v2",            "GET ",                    False),  # Testing method with trailing space
    ("lambda_v2",            "PO$T",                    False),  # Testing method with special character
    ("lambda_v2",            "UNKNOWNMETHOD",           False),  # Testing completely unknown method name
    ("lambda_v2",            None,                      False),  # Testing None method (Not supported)
    ("lambda_v2",            ["Get", None, "POST"],     False),  # Testing None in array of methods
    ("lambda_v2",            ["Get", "GET1", "POST"],   False),  # Testing unknown method in array of methods
    ("lambda_v2",            "HEAD",                    False),  # Method that shouldn"t have body
    ("lambda_v2",            [],                        False),  # Testing empty array of methods
    ("lambda_v2",            ["Get", [], "POST"],       False),  # Testing empty array in array of methods
    ("lambda_v2",            ["Get", 1, "POST"],        False),  # Testing number in array of methods    
    ])
async def test_http_methods(app, handler_type, method, is_async):
    """Test HTTP methods with additional edge cases"""
    try:
        if is_async:
            @app.route("/methods/", methods=method)
            async def test_handler():
                return str(method)
        else:
            @app.route("/methods/", methods=method)
            def test_handler():
                return str(method)
    except Exception as e:
        if isinstance(method, str) or method is None or method == []:  # If the method is a list (e.g., ["GET", "POST"])
            methods = [method]
        else:
            methods = method
        if any(item in methods for item in ["GET1", "GET ", "PO$T", "UNKNOWNMETHOD", None, [], 1]): # Check if any method is invalid
            assert "is not supported." in str(e)
            return  # Return early to mark this test as passed without executing further
        else:
            raise e

    if isinstance(method, str):  # If the method is a list (e.g., ["GET", "POST"])
        methods = [method]
    else:
        methods = method
    for m in methods:
        response = await asgi_handler(app, handler_type, method=m, path="methods/")

        if method == "HEAD":  # Handle HEAD method
            assert response["status"] == 200
            assert response["body"] == ""
        elif method in ["GET1", "GET ", "PO$T", "UNKNOWNMETHOD"]:  # Handle unknown method
            assert response["status"] == 405  # Method Not Allowed or similar
        else:
            assert response["status"] == 200
            assert response["body"] == str(method)  # Normal methods
    
@pytest.mark.parametrize(
    "handler_type,    path,                 method,     response_content", [
    #---------------------------------------------------------#
    ("asgi",        "hello",                "POST",     "Hello, World!"),
    ("asgi",        "goodbye",              "POST",     "Goodbye, World!"),
    ("lambda_v1",   "hello",                "POST",     "Hello, World!"),
    ("lambda_v1",   "goodbye",              "POST",     "Goodbye, World!"),
    ("lambda_v2",   "hello",                "POST",     "Hello, World!"),
    ("lambda_v2",   "goodbye",              "POST",     "Goodbye, World!"),
    # Tests for regex-based routes
    ("asgi",        "regex/match/anything", "POST",     "Matched: regex/match/anything"),
    ("lambda_v1",   "regex/match/anything", "POST",     "Matched: regex/match/anything"),
    ("lambda_v2",   "regex/match/anything", "POST",     "Matched: regex/match/anything"),
    ("asgi",        "prefix/match/anything","POST",     "Prefix: match/anything"),
    ("lambda_v1",   "prefix/match/anything","POST",     "Prefix: match/anything"),
    ("lambda_v2",   "prefix/match/anything","POST",     "prefix: match/anything"),

])
async def test_route_decorator(handler_type, app, path, method, response_content):
    """Test routing including regex-based routes"""
    
    if "regex" in path:
        @app.route("/<url:re:.+>", methods=method)
        async def handler(url):
            return f"Matched: {url}"
    elif "prefix" in path:
        @app.route("/prefix/<url:re:.+>", methods=method)
        async def handler(url):
            return f"Prefix: {url}"
    else:
        @app.route(f"/{path}", methods=method)
        async def handler():
            return response_content
    
    response = await asgi_handler(app, handler_type, method=method, path=path)
    
    assert response["status"] == 200
    assert response["body"] == response_content if "regex" not in path and "prefix" not in path else f"Matched: {path}" if "regex" in path else f"Prefix: {path[7:]}"
    
    if "regex" not in path and "prefix" not in path:
        response = await asgi_handler(app, handler_type, method=method, path=f"{path}/not/found")
    
        assert response["status"] == 404
        assert response["body"] == "Not Found"

@pytest.mark.parametrize(
    "handler_type,    path,                 method,     response_content", [
    #---------------------------------------------------------#
    # Tests for regex-based routes
    ("asgi",        "a/match/anything", "POST",     "Matched: a match/anything"),
    ("lambda_v1",   "a/match/anything", "POST",     "Matched: a match/anything"),
    ("lambda_v2",   "a/match/anything", "POST",     "Matched: a match/anything"),
    ("asgi",        "b/anything",       "POST",     "Matched: b anything"),
    ("lambda_v1",   "b/anything",       "POST",     "Matched: b anything"),
    ("lambda_v2",   "b/anything",       "POST",     "Matched: b anything"),

])
async def test_route_decorator_and_path_param(handler_type, app, path, method, response_content):
    """Test routing including regex-based routes"""
    
    @app.route("/{prefix}/<url:re:.+>", methods=method)
    async def handler(prefix, url):
        return f"Matched: {prefix} {url}"
    
    response = await asgi_handler(app, handler_type, method=method, path=path)
    
    assert response["status"] == 200
    assert response["body"] == response_content

@pytest.mark.parametrize(
    "handler_type,    path,                 method,     response_content", [
    #---------------------------------------------------------#
    # Tests for regex-based routes
    ("asgi",        "a/b/e/match/anything", "POST",     "Matched: a b e match/anything"),
    ("lambda_v1",   "a/b/e/match/anything", "POST",     "Matched: a b e match/anything"),
    ("lambda_v2",   "a/b/e/match/anything", "POST",     "Matched: a b e match/anything"),
    ("asgi",        "c/d/e/anything",       "POST",     "Matched: c d e anything"),
    ("lambda_v1",   "c/d/e/anything",       "POST",     "Matched: c d e anything"),
    ("lambda_v2",   "c/d/e/anything",       "POST",     "Matched: c d e anything"),

])
async def test_route_decorator_and_path_params(handler_type, app, path, method, response_content):
    """Test routing including regex-based routes"""
    
    @app.route("/{part1}/{part2}/{part3}/<url:re:.+>", methods=method)
    async def handler(part1, part2, part3, url):
        return f"Matched: {part1} {part2} {part3} {url}"
    
    response = await asgi_handler(app, handler_type, method=method, path=path)
    
    assert response["status"] == 200
    assert response["body"] == response_content

@pytest.mark.parametrize(
    "handler_type,    path,                 method,     expected_response", [
    #---------------------------------------------------------#
    # Test that both routes can coexist
    ("asgi",        "a/b/something/else", "GET",     {"route": "proxy", "a": "a", "b": "b", "proxy": "something/else"}),
    ("asgi",        "a/b",                "GET",     {"route": "simple", "a": "a", "b": "b"}),
    ("lambda_v1",   "a/b/something/else", "GET",     {"route": "proxy", "a": "a", "b": "b", "proxy": "something/else"}),
    ("lambda_v1",   "a/b",                "GET",     {"route": "simple", "a": "a", "b": "b"}),
    ("lambda_v2",   "a/b/something/else", "GET",     {"route": "proxy", "a": "a", "b": "b", "proxy": "something/else"}),
    ("lambda_v2",   "a/b",                "GET",     {"route": "simple", "a": "a", "b": "b"}),
])
async def test_dual_routes_with_proxy_and_simple(handler_type, app, path, method, expected_response):
    """Test that both {A}/{B}/<proxy:re:.+> and {A}/{B} routes can coexist."""
    
    # Register the more specific proxy route first
    @app.route("/{a}/{b}/<proxy:re:.+>", methods=method)
    async def proxy_handler(a, b, proxy):
        return {"route": "proxy", "a": a, "b": b, "proxy": proxy}
    
    # Register the simpler route second
    @app.route("/{a}/{b}", methods=method)
    async def simple_handler(a, b):
        return {"route": "simple", "a": a, "b": b}
    
    response = await asgi_handler(app, handler_type, method=method, path=path)
    
    assert response["status"] == 200
    assert response["body"] == expected_response





@pytest.mark.parametrize(
    "handler_type,      route_path,                 path,                       response_content,          method,    is_async", [
    #------------------------------------------------------------------------------------------------------------------------#
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "GET",      True),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "POST",     True),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PUT",      True),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "DELETE",   True),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PATCH",    True),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "OPTIONS",  True),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "GET",      True),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "POST",     True),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PUT",      True),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "DELETE",   True),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PATCH",    True),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "OPTIONS",  True),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "GET",      True),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "POST",     True),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PUT",      True),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "DELETE",   True),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PATCH",    True),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "OPTIONS",  True),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "GET",      True),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "POST",     True),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PUT",      True),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "DELETE",   True),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PATCH",    True),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "OPTIONS",  True),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "GET",      True),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "POST",     True),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PUT",      True),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "DELETE",   True),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PATCH",    True),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "OPTIONS",  True),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "GET",      True),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "POST",     True),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PUT",      True),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "DELETE",   True),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PATCH",    True),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "OPTIONS",  True),
    #------------------------------------------------------------------------------------------------------------------------#
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "GET",      False),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "POST",     False),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PUT",      False),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "DELETE",   False),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PATCH",    False),
    ("asgi",        "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "OPTIONS",  False),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "GET",      False),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "POST",     False),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PUT",      False),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "DELETE",   False),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PATCH",    False),
    ("asgi",        "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "OPTIONS",  False),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "GET",      False),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "POST",     False),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PUT",      False),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "DELETE",   False),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PATCH",    False),
    ("lambda_v1",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "OPTIONS",  False),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "GET",      False),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "POST",     False),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PUT",      False),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "DELETE",   False),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PATCH",    False),
    ("lambda_v1",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "OPTIONS",  False),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "GET",      False),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "POST",     False),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PUT",      False),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "DELETE",   False),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "PATCH",    False),
    ("lambda_v2",   "/user/{id}",               "user/123",                 {"id": "123", "id2": 0},        "OPTIONS",  False),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "GET",      False),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "POST",     False),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PUT",      False),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "DELETE",   False),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "PATCH",    False),
    ("lambda_v2",   "/product/{id}/and/{id2}",  "product/456/and/457",      {"id": "456", "id2": "457"},    "OPTIONS",  False),
    ])
async def test_path_params(handler_type, app, route_path, method, response_content, path, is_async):
    """Test routing with path parameters and multiple methods"""
    if is_async:
        @app.route(route_path, methods=method)
        async def handler(id=0, id2=0):
            return {"id": id, "id2": id2}
    else:
        @app.route(route_path, methods=method)
        def handler(id=0, id2=0):
            return {"id": id, "id2": id2}
        
    response = await asgi_handler(app, handler_type, method=method, path=path)        
    
    assert response["status"] == 200
    assert response["body"] == response_content

@pytest.mark.parametrize(
    "handler_type,              route_path,             path_wildcard,              path,              method", [
    #----------------------------------------------------------------------------------------------------------#
    ("asgi",            "/products/{path_part:path}",       "456",          "products/456",             "POST"),
    ("asgi",            "/products/{path_part:path}",       "456",          "products/456",             "GET"),
    ("asgi",            "/products/{path_part:path}",       "456/457",      "products/456/457",         "POST"),
    ("asgi",            "/products/{path_part:path}",       "456/457",      "products/456/457",         "GET"),
    ("asgi",            "/products/{path_part:path}",       "456/and/457",  "products/456/and/457",     "POST"),
    ("asgi",            "/products/{path_part:path}",       "456/and/457",  "products/456/and/457",     "GET"),
    ("asgi",            "/products/{path_part:path}/end",   "456/and/457",  "products/456/and/457/end", "POST"),
    ("asgi",            "/products/{path_part:path}/end",   "456/and/457",  "products/456/and/457/end", "GET"),
    ("lambda_v1",       "/products/{path_part:path}",       "456",          "products/456",             "POST"),
    ("lambda_v1",       "/products/{path_part:path}",       "456",          "products/456",             "GET"),
    ("lambda_v1",       "/products/{path_part:path}",       "456/457",      "products/456/457",         "POST"),
    ("lambda_v1",       "/products/{path_part:path}",       "456/457",      "products/456/457",         "GET"),
    ("lambda_v1",       "/products/{path_part:path}",       "456/and/457",  "products/456/and/457",     "POST"),
    ("lambda_v1",       "/products/{path_part:path}",       "456/and/457",  "products/456/and/457",     "GET"),
    ("lambda_v1",       "/products/{path_part:path}/end",   "456/and/457",  "products/456/and/457/end", "POST"),
    ("lambda_v1",       "/products/{path_part:path}/end",   "456/and/457",  "products/456/and/457/end", "GET"),
    ("lambda_v2",       "/products/{path_part:path}",       "456",          "products/456",             "POST"),
    ("lambda_v2",       "/products/{path_part:path}",       "456",          "products/456",             "GET"),
    ("lambda_v2",       "/products/{path_part:path}",       "456/457",      "products/456/457",         "POST"),
    ("lambda_v2",       "/products/{path_part:path}",       "456/457",      "products/456/457",         "GET"),
    ("lambda_v2",       "/products/{path_part:path}",       "456/and/457",  "products/456/and/457",     "POST"),
    ("lambda_v2",       "/products/{path_part:path}",       "456/and/457",  "products/456/and/457",     "GET"),
    ("lambda_v2",       "/products/{path_part:path}/end",   "456/and/457",  "products/456/and/457/end", "POST"),
    ("lambda_v2",       "/products/{path_part:path}/end",   "456/and/457",  "products/456/and/457/end", "GET"),
    ])
async def test_path_as_param(handler_type, app, route_path, method, path, path_wildcard):
    """Test routing with path as parameter"""
    @app.route(route_path, methods=method)
    async def handler(path_part: str):
        return path_part
    
    response = await asgi_handler(app, handler_type, method=method, path=path)        
    
    assert response["status"] == 200
    assert response["body"] == path_wildcard

@pytest.mark.parametrize(
    "handler_type,      path,          method, error_code,      error", [
    #---------------------------------------------------------------------#
    ("asgi",        "user/xyz",         "GET",      400,    "Bad Request"), 
    ("asgi",        "user/xyz",         "POST",     400,    "Bad Request"),
    ("asgi",        "product/xyz",      "GET",      400,    "Bad Request"), 
    ("asgi",        "product/xyz",      "POST",     400,    "Bad Request"),
    ("asgi",        "product/",         "GET",      404,    "Not Found"), 
    ("asgi",        "product/",         "POST",     404,    "Not Found"), 
    ("asgi",        "missing/",         "POST",     404,    "Not Found"), 
    ("lambda_v1",   "user/xyz",         "GET",      400,    "Bad Request"), 
    ("lambda_v1",   "user/xyz",         "POST",     400,    "Bad Request"),
    ("lambda_v1",   "product/xyz",      "GET",      400,    "Bad Request"), 
    ("lambda_v1",   "product/xyz",      "POST",     400,    "Bad Request"),
    ("lambda_v1",   "product/",         "GET",      404,    "Not Found"), 
    ("lambda_v1",   "product/",         "POST",     404,    "Not Found"), 
    ("lambda_v1",   "missing/",         "POST",     404,    "Not Found"), 
    ("lambda_v2",   "user/xyz",         "GET",      400,    "Bad Request"), 
    ("lambda_v2",   "user/xyz",         "POST",     400,    "Bad Request"),
    ("lambda_v2",   "product/xyz",      "GET",      400,    "Bad Request"), 
    ("lambda_v2",   "product/xyz",      "POST",     400,    "Bad Request"),
    ("lambda_v2",   "product/",         "GET",      404,    "Not Found"), 
    ("lambda_v2",   "product/",         "POST",     404,    "Not Found"), 
    ("lambda_v2",   "missing/",         "POST",     404,    "Not Found"), 
    ])
async def test_invalid_path_params(handler_type, app, path, method, error_code, error):
    """Test invalid path parameters"""
    @app.route("/user/{user_id}", methods=method)
    async def user_handler(user_name):
        return user_name

    @app.route("/product/{product_id}", methods=method)
    async def product_handler():
        return True
    
    response = await asgi_handler(app, handler_type, method=method, path=path)

    assert response["status"] == error_code
    assert response["body"] == error

@pytest.mark.parametrize(
    "handler_type,          query_string,          method,              expected_params,               is_async", [
    #---------------------------------------------------------------------------------------------------------#
    ("asgi",        "?key1=value1&key2=value2",     "GET",      {"key1": "value1", "key2": "value2"},   True),
    ("asgi",        "?key1=value1&key2=value2",     "POST",     {"key1": "value1", "key2": "value2"},   True),
    ("asgi",        "",                             "GET",      {},                                     True),
    ("asgi",        "",                             "POST",     {},                                     True),
    ("lambda_v1",   "?key1=value1&key2=value2",     "GET",      {"key1": "value1", "key2": "value2"},   True),
    ("lambda_v1",   "?key1=value1&key2=value2",     "POST",     {"key1": "value1", "key2": "value2"},   True),
    ("lambda_v1",   "",                             "GET",      {},                                     True),
    ("lambda_v1",   "",                             "POST",     {},                                     True),
    ("lambda_v2",   "?key1=value1&key2=value2",     "GET",      {"key1": "value1", "key2": "value2"},   True),
    ("lambda_v2",   "?key1=value1&key2=value2",     "POST",     {"key1": "value1", "key2": "value2"},   True),
    ("lambda_v2",   "",                             "GET",      {},                                     True),
    ("lambda_v2",   "",                             "POST",     {},                                     True),
     #---------------------------------------------------------------------------------------------------------#
    ("asgi",        "?key1=value1&key2=value2",     "GET",      {"key1": "value1", "key2": "value2"},   False),
    ("asgi",        "?key1=value1&key2=value2",     "POST",     {"key1": "value1", "key2": "value2"},   False),
    ("asgi",        "",                             "GET",      {},                                     False),
    ("asgi",        "",                             "POST",     {},                                     False),
    ("lambda_v1",   "?key1=value1&key2=value2",     "GET",      {"key1": "value1", "key2": "value2"},   False),
    ("lambda_v1",   "?key1=value1&key2=value2",     "POST",     {"key1": "value1", "key2": "value2"},   False),
    ("lambda_v1",   "",                             "GET",      {},                                     False),
    ("lambda_v1",   "",                             "POST",     {},                                     False),
    ("lambda_v2",   "?key1=value1&key2=value2",     "GET",      {"key1": "value1", "key2": "value2"},   False),
    ("lambda_v2",   "?key1=value1&key2=value2",     "POST",     {"key1": "value1", "key2": "value2"},   False),
    ("lambda_v2",   "",                             "GET",      {},                                     False),
    ("lambda_v2",   "",                             "POST",     {},                                     False),
    ])
async def test_query_params(handler_type, app, query_string, method, expected_params, is_async):
    """Test query parameters"""
    if is_async:
        @app.route(f"/query_params/", methods=method)
        async def handler():
            query_params = request.query_params
            return query_params
    else:
        @app.route(f"/query_params/", methods=method)
        def handler():
            query_params = request.query_params
            return query_params
        
    response = await asgi_handler(app, handler_type, method=method, path=f"query_params/{query_string}")

    assert response["status"] == 200
    assert response["body"] == expected_params

@pytest.mark.parametrize(
    "handler_type, handler_exception, method, is_async", [
    #------------------------------------------------------------------------#
    ("asgi",        ValueError("Test ValueError", True),    "GET",      True), 
    ("asgi",        ValueError("Test ValueError", True),    "POST",     True),
    ("asgi",        KeyError("Test KeyError", True),        "GET",      True), 
    ("asgi",        KeyError("Test KeyError", True),        "POST",     True),
    ("lambda_v1",   ValueError("Test ValueError", True),    "GET",      True), 
    ("lambda_v1",   ValueError("Test ValueError", True),    "POST",     True),
    ("lambda_v1",   KeyError("Test KeyError", True),        "GET",      True), 
    ("lambda_v1",   KeyError("Test KeyError", True),        "POST",     True),
    ("lambda_v2",   ValueError("Test ValueError", True),    "GET",      True), 
    ("lambda_v2",   ValueError("Test ValueError", True),    "POST",     True),
    ("lambda_v2",   KeyError("Test KeyError", True),        "GET",      True), 
    ("lambda_v2",   KeyError("Test KeyError", True),        "POST",     True),
    #------------------------------------------------------------------------#
    ("asgi",        ValueError("Test ValueError", True),    "GET",      False), 
    ("asgi",        ValueError("Test ValueError", True),    "POST",     False),
    ("asgi",        KeyError("Test KeyError", True),        "GET",      False), 
    ("asgi",        KeyError("Test KeyError", True),        "POST",     False),
    ("lambda_v1",   ValueError("Test ValueError", True),    "GET",      False), 
    ("lambda_v1",   ValueError("Test ValueError", True),    "POST",     False),
    ("lambda_v1",   KeyError("Test KeyError", True),        "GET",      False), 
    ("lambda_v1",   KeyError("Test KeyError", True),        "POST",     False),
    ("lambda_v2",   ValueError("Test ValueError", True),    "GET",      False), 
    ("lambda_v2",   ValueError("Test ValueError", True),    "POST",     False),
    ("lambda_v2",   KeyError("Test KeyError", True),        "GET",      False), 
    ("lambda_v2",   KeyError("Test KeyError", True),        "POST",     False),
    ])
async def test_custom_exceptions(handler_type, app, method, handler_exception, is_async):
    """Test custom exceptions"""
    if is_async:
        @app.route(f"/exceptions/", methods=method)
        async def faulty_handler():
            raise handler_exception
    else:
        @app.route(f"/exceptions/", methods=method)
        def faulty_handler():
            raise handler_exception

    response = await asgi_handler(app, handler_type, method=method, path="exceptions/")

    assert response["status"] == 500
    assert response["body"] == "Internal Server Error"

@pytest.mark.parametrize(
    "handler_type, error_code, method,     is_async", [
    #---------------------------------------------#
    ("asgi",        500,        "GET",      True), 
    ("asgi",        500,        "POST",     True), 
    ("asgi",        501,        "GET",      True), 
    ("asgi",        501,        "POST",     True), 
    ("asgi",        502,        "GET",      True), 
    ("asgi",        502,        "POST",     True),
    ("lambda_v1",   500,        "GET",      True), 
    ("lambda_v1",   500,        "POST",     True), 
    ("lambda_v1",   501,        "GET",      True), 
    ("lambda_v1",   501,        "POST",     True), 
    ("lambda_v1",   502,        "GET",      True), 
    ("lambda_v1",   502,        "POST",     True),
    ("lambda_v2",   500,        "GET",      True), 
    ("lambda_v2",   500,        "POST",     True), 
    ("lambda_v2",   501,        "GET",      True), 
    ("lambda_v2",   501,        "POST",     True), 
    ("lambda_v2",   502,        "GET",      True), 
    ("lambda_v2",   502,        "POST",     True),
    #---------------------------------------------#
    ("asgi",        500,        "GET",      False), 
    ("asgi",        500,        "POST",     False), 
    ("asgi",        501,        "GET",      False), 
    ("asgi",        501,        "POST",     False), 
    ("asgi",        502,        "GET",      False), 
    ("asgi",        502,        "POST",     False),
    ("lambda_v1",   500,        "GET",      False), 
    ("lambda_v1",   500,        "POST",     False), 
    ("lambda_v1",   501,        "GET",      False), 
    ("lambda_v1",   501,        "POST",     False), 
    ("lambda_v1",   502,        "GET",      False), 
    ("lambda_v1",   502,        "POST",     False),
    ("lambda_v2",   500,        "GET",      False), 
    ("lambda_v2",   500,        "POST",     False), 
    ("lambda_v2",   501,        "GET",      False), 
    ("lambda_v2",   501,        "POST",     False), 
    ("lambda_v2",   502,        "GET",      False), 
    ("lambda_v2",   502,        "POST",     False),
    ])
async def test_custom_error_codes(handler_type, app, method, error_code, is_async):
    """Test custom error codes"""
    if is_async:
        @app.route(f"/errors/", methods=method)
        async def faulty_handler():
            response = Response(content=f"{error_code} error")
            response.status_code = int(error_code)
            return response
    else:
        @app.route(f"/errors/", methods=method)
        def faulty_handler():
            response = Response(content=f"{error_code} error")
            response.status_code = int(error_code)
            return response
        
    response = await asgi_handler(app, handler_type, method=method, path="errors/")

    assert response["status"] == error_code
    assert response["body"] == f"{error_code} error"

@pytest.mark.parametrize(
    "handler_type,      payload", [
    #---------------------------------------------#
    ("asgi",        b"a" * 10**4),          # Large payload
    ("asgi",        b"{'key': 'value'}"),   # XML-like content
    ("asgi",        b""),                   # Empty body
    ("lambda_v1",   b"a" * 10**4),          # Large payload
    ("lambda_v1",   b"{'key': 'value'}"),   # XML-like content
    ("lambda_v1",   b""),                   # Empty body
    ("lambda_v2",   b"a" * 10**4),          # Large payload
    ("lambda_v2",   b"{'key': 'value'}"),   # XML-like content
    ("lambda_v2",   b"")])                  # Empty body
async def test_large_request(handler_type, app, payload):
    """Test large payloads request"""
    @app.route(f"/payload/", methods="POST")
    async def handler():
        assert request.body == payload
        return True
    
    response = await asgi_handler(app, handler_type, method="POST", path="payload/", body=payload)

    assert response["status"] == 200
    assert response["body"] == True

@pytest.mark.parametrize(
    "handler_type,      payload", [
    #---------------------------------------------#
    ("asgi",        b"a" * 10**4),          # Large payload
    ("asgi",        b"{'key': 'value'}"),   # XML-like content
    ("asgi",        b""),                   # Empty body
    ("lambda_v1",   b"a" * 10**4),          # Large payload
    ("lambda_v1",   b"{'key': 'value'}"),   # XML-like content
    ("lambda_v1",   b""),                   # Empty body
    ("lambda_v2",   b"a" * 10**4),          # Large payload
    ("lambda_v2",   b"{'key': 'value'}"),   # XML-like content
    ("lambda_v2",   b""),                   # Empty body
    ])
async def test_large_response(handler_type, app, payload):    
    """Test large payloads response"""
    @app.route(f"/payload/", methods="POST")
    async def handler():
        return payload
   
    response = await asgi_handler(app, handler_type, method="POST", path="payload/", body=None)

    assert response["status"] == 200
    assert response["body"] == payload

@pytest.mark.parametrize(
    "extra_file,        should_load", [
    #-------------------------------#
    ("ignored.txt",         False),     # Non-Python file should not load
    ("__init__.py",         False),     # __init__.py should not load
    ("valid_service.py",    True),      # Python service file should load
])
def test_boot_file_handling(app, temp_service_directory, extra_file, should_load):
    """Test `boot` handles different types of files appropriately."""
    if should_load:
        create_mock_service_file(temp_service_directory, extra_file, "def handler(): return 'Valid Service'")
    else:
        with open(os.path.join(temp_service_directory, extra_file), "w") as f:
            f.write("This should not be loaded")

    app.boot(directory=temp_service_directory)
    assert app.app._services_loaded is True

@pytest.mark.parametrize(
    "invalid_content,                      exception_type", [
    #---------------------------------------------------#
    ("raise ValueError('Custom error')",    ValueError),
    ("def : invalid syntax",                SyntaxError),
    ("xxxxxxxxxxxxxxxxxxxx",                NameError),
])
def test_boot_handles_service_loading_exceptions(app, temp_service_directory, invalid_content, exception_type):
    """Ensure `boot` handles exceptions during service loading."""
    create_mock_service_file(temp_service_directory, "invalid_service.py", invalid_content)

    with pytest.raises(exception_type):
        app.boot(directory=temp_service_directory)

def test_boot_loads_services(app, temp_service_directory):
    """Test the `boot` method loads services."""
    app.boot(directory=temp_service_directory)
    assert app.app._services_loaded is True

def test_reboot_resets_and_loads_services(app, temp_service_directory):
    """Test the `reboot` method resets and reloads services."""
    with patch("cloudx.asgi.Router.reset_instance") as mock_reset:
        app.boot(directory=temp_service_directory)
        app.reboot(directory=temp_service_directory)
        mock_reset.assert_called_once()
        assert app.app._services_loaded is True

def test_reboot_clears_state(app, temp_service_directory):
    """Ensure `reboot` clears state and reloads services."""
    with patch("cloudx.asgi.Router.reset_instance") as mock_reset:
        app.boot(directory=temp_service_directory)
        app.reboot(directory=temp_service_directory)
        assert mock_reset.called
        assert app.app._services_loaded is True

def test_boot_empty_directory(app):
    """Test `boot` with an empty directory."""
    with tempfile.TemporaryDirectory() as temp_dir:
        app.boot(directory=temp_dir)
        assert app.app._services_loaded is True

def test_boot_uses_caller_directory(app):
    """Test `boot` uses the caller"s directory if no directory is specified."""
    # Mock `inspect.stack()` to return a properly formatted frame info list
    mock_frame = MagicMock()
    mock_frame.filename = __file__  # Current file simulates the caller

    with patch("inspect.stack", return_value=[None, mock_frame]):
        with patch("os.path.dirname", return_value="mocked_directory") as mock_dirname:
            app.boot()
            mock_dirname.assert_called_once_with(__file__)  # Ensure it called dirname correctly
            assert app.app._services_loaded is True
