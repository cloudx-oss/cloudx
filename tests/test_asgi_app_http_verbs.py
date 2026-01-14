import json
import pytest
import asyncio
from unittest.mock import patch, MagicMock
from httpx import AsyncClient, ASGITransport
from urllib.parse import urlparse, parse_qs
from cloudx import request, Response
from tests.aws_events import load_event

async def asgi_handler(asgi_app, handler_type, method, path, headers=None, body=None, query_string=None):
    async def asgi(method, path, headers=None, body=None):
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

        if response.content_type and response.content_type.startswith("application/json"):
            response_body = response.json
        elif response.content_type and response.content_type.startswith("text/"):
            response_body = response.text
        elif response.content_type == "application/octet-stream":
            response_body = response.body 
        elif response.body == "":
            response_body = None
        else:
            try:
                response_body = response.json
            except:
                response_body = response.body or None
        
        return {"status": response.status_code, "body": response_body, "headers": response.headers}
        
    def apigateway_v1(method, path, headers=None, body=None, query_params=None):
        event = load_event("api_gateway_v1_event")
        event["httpMethod"] = method
        event["pathParameters"]["proxy"] = path
        event["body"] = json.dumps(body) if body is not None and not isinstance(body, str) else body
        if headers is not None: event["headers"] = headers 
        if query_params is not None: event["queryStringParameters"] = query_params
        context = {}
        response = asgi_app.aws_lambda_handler(event, context)
        
        if "content-type" in response["headers"] and response["headers"]["content-type"].startswith("application/json"):
            try:
                response_body = json.loads(response["body"])
            except:
                response_body = response["body"]
        elif "content-type" in response["headers"] and response["headers"]["content-type"].startswith("text/"):
            response_body = response["body"]
        elif "content-type" in response["headers"] and response["headers"]["content-type"] == "application/octet-stream":
            try:
                response_body = response["body"].encode()  
            except AttributeError:
                response_body = response["body"]
        elif "content-type" not in response["headers"] or response["headers"]["content-type"] == "":
            response_body = None
        else:
            response_body = response["body"]
        
        return {"status": response["statusCode"], "body": response_body, "headers": response["headers"]}
        
    def apigateway_v2(method, path, headers=None, body=None, query_params=None):
        event = load_event("api_gateway_v2_event")
        event["requestContext"]["http"]["method"] = method
        event["requestContext"]["http"]["path"] = path
        event["body"] = json.dumps(body) if body is not None and not isinstance(body, str) else body
        if headers is not None: event["headers"] = headers 
        if query_params is not None: event["queryStringParameters"] = query_params
        context = {}
        response = asgi_app.aws_lambda_handler(event, context)
        
        if "content-type" in response["headers"] and response["headers"]["content-type"].startswith("application/json"):
            try:
                response_body = json.loads(response["body"])
            except:
                response_body = response["body"]
        elif "content-type" in response["headers"] and response["headers"]["content-type"].startswith("text/"):
            response_body = response["body"]
        elif "content-type" in response["headers"] and response["headers"]["content-type"] == "application/octet-stream":
            try:
                response_body = response["body"].encode()  
            except AttributeError:
                response_body = response["body"]
        elif "content-type" not in response["headers"] or response["headers"]["content-type"] == "":
            response_body = None
        else:
            response_body = response["body"]
        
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


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_get_method(app, handler_type, is_async):
    """Test the GET method handler."""
    test_data = {"message": "GET method test"}
    
    if is_async:
        @app.get("/get-test")
        async def get_handler():
            return test_data
    else:
        @app.get("/get-test")
        def get_handler():
            return test_data
    
    response = await asgi_handler(app, handler_type, "GET", "get-test")
    
    assert response["status"] == 200
    assert response["body"] == test_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_post_method(app, handler_type, is_async):
    """Test the POST method handler."""
    request_data = {"data": "test post data"}
    test_data = {"message": "POST method test", "received": request_data}
    
    if is_async:
        @app.post("/post-test")
        async def post_handler():
            assert request.json == request_data
            return test_data
    else:
        @app.post("/post-test")
        def post_handler():
            assert request.json == request_data
            return test_data
    
    response = await asgi_handler(app, handler_type, "POST", "post-test", body=request_data)
    
    assert response["status"] == 200
    assert response["body"] == test_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_put_method(app, handler_type, is_async):
    """Test the PUT method handler."""
    request_data = {"id": 123, "data": "updated data"}
    test_data = {"message": "PUT method test", "updated": True}
    
    if is_async:
        @app.put("/put-test")
        async def put_handler():
            assert request.json == request_data
            return test_data
    else:
        @app.put("/put-test")
        def put_handler():
            assert request.json == request_data
            return test_data
    
    response = await asgi_handler(app, handler_type, "PUT", "put-test", body=request_data)
    
    assert response["status"] == 200
    assert response["body"] == test_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_delete_method(app, handler_type, is_async):
    """Test the DELETE method handler."""
    test_data = {"message": "DELETE method test", "deleted": True}
    
    if is_async:
        @app.delete("/delete-test")
        async def delete_handler():
            return test_data
    else:
        @app.delete("/delete-test")
        def delete_handler():
            return test_data
    
    response = await asgi_handler(app, handler_type, "DELETE", "delete-test")
    
    assert response["status"] == 200
    assert response["body"] == test_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_patch_method(app, handler_type, is_async):
    """Test the PATCH method handler."""
    request_data = {"field": "new value"}
    test_data = {"message": "PATCH method test", "patched": True}
    
    if is_async:
        @app.patch("/patch-test")
        async def patch_handler():
            assert request.json == request_data
            return test_data
    else:
        @app.patch("/patch-test")
        def patch_handler():
            assert request.json == request_data
            return test_data
    
    response = await asgi_handler(app, handler_type, "PATCH", "patch-test", body=request_data)
    
    assert response["status"] == 200
    assert response["body"] == test_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_options_method(app, handler_type, is_async):
    """Test the OPTIONS method handler."""
    test_data = {
        "methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"]
    }
    
    if is_async:
        @app.options("/options-test")
        async def options_handler():
            return test_data
    else:
        @app.options("/options-test")
        def options_handler():
            return test_data
    
    response = await asgi_handler(app, handler_type, "OPTIONS", "options-test")
    
    assert response["status"] == 200
    assert response["body"] == test_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_head_method(app, handler_type, is_async):
    """Test the HEAD method handler."""
    if is_async:
        @app.head("/head-test")
        async def head_handler():
            # HEAD should return no body, but we return data to check that it's correctly stripped
            return {"data": "This should not be returned for HEAD requests"}
    else:
        @app.head("/head-test")
        def head_handler():
            # HEAD should return no body, but we return data to check that it's correctly stripped
            return {"data": "This should not be returned for HEAD requests"}
    
    response = await asgi_handler(app, handler_type, "HEAD", "head-test")
    
    assert response["status"] == 200
    # Head should have no body
    assert response["body"] is None or response["body"] == "" or response["body"] == b""


@pytest.mark.parametrize("handler_type, method, is_async", [
    ("asgi", "GET", True),
    ("asgi", "POST", True),
    ("asgi", "PUT", True),
    ("asgi", "DELETE", True),
    ("asgi", "PATCH", True),
    ("asgi", "OPTIONS", True),
    ("asgi", "HEAD", True),
    ("lambda_v1", "GET", True),
    ("lambda_v1", "POST", True),
    ("lambda_v1", "PUT", True),
    ("lambda_v1", "DELETE", True),
    ("lambda_v1", "PATCH", True),
    ("lambda_v1", "OPTIONS", True),
    ("lambda_v1", "HEAD", True),
    ("lambda_v2", "GET", True),
    ("lambda_v2", "POST", True),
    ("lambda_v2", "PUT", True),
    ("lambda_v2", "DELETE", True),
    ("lambda_v2", "PATCH", True),
    ("lambda_v2", "OPTIONS", True),
    ("lambda_v2", "HEAD", True),
    ("asgi", "GET", False),
    ("asgi", "POST", False),
    ("asgi", "PUT", False),
    ("asgi", "DELETE", False),
    ("asgi", "PATCH", False),
    ("asgi", "OPTIONS", False),
    ("asgi", "HEAD", False),
    ("lambda_v1", "GET", False),
    ("lambda_v1", "POST", False),
    ("lambda_v1", "PUT", False),
    ("lambda_v1", "DELETE", False),
    ("lambda_v1", "PATCH", False),
    ("lambda_v1", "OPTIONS", False),
    ("lambda_v1", "HEAD", False),
    ("lambda_v2", "GET", False),
    ("lambda_v2", "POST", False),
    ("lambda_v2", "PUT", False),
    ("lambda_v2", "DELETE", False),
    ("lambda_v2", "PATCH", False),
    ("lambda_v2", "OPTIONS", False),
    ("lambda_v2", "HEAD", False),
])
async def test_combined_verb_test(app, handler_type, method, is_async):
    """Test all HTTP verb methods in a single parametrized test."""
    path = f"{method.lower()}-combined"
    request_data = {"test": "data"} if method not in ["GET", "HEAD"] else None
    expected_data = {"method": method, "received": request_data}
    
    # Register the appropriate handler based on the method
    if method == "GET":
        if is_async:
            @app.get(f"/{path}")
            async def handler():
                return expected_data
        else:
            @app.get(f"/{path}")
            def handler():
                return expected_data
    elif method == "POST":
        if is_async:
            @app.post(f"/{path}")
            async def handler():
                assert request.json == request_data
                return expected_data
        else:
            @app.post(f"/{path}")
            def handler():
                assert request.json == request_data
                return expected_data
    elif method == "PUT":
        if is_async:
            @app.put(f"/{path}")
            async def handler():
                assert request.json == request_data
                return expected_data
        else:
            @app.put(f"/{path}")
            def handler():
                assert request.json == request_data
                return expected_data
    elif method == "DELETE":
        if is_async:
            @app.delete(f"/{path}")
            async def handler():
                return expected_data
        else:
            @app.delete(f"/{path}")
            def handler():
                return expected_data
    elif method == "PATCH":
        if is_async:
            @app.patch(f"/{path}")
            async def handler():
                assert request.json == request_data
                return expected_data
        else:
            @app.patch(f"/{path}")
            def handler():
                assert request.json == request_data
                return expected_data
    elif method == "OPTIONS":
        if is_async:
            @app.options(f"/{path}")
            async def handler():
                return expected_data
        else:
            @app.options(f"/{path}")
            def handler():
                return expected_data
    elif method == "HEAD":
        if is_async:
            @app.head(f"/{path}")
            async def handler():
                return expected_data
        else:
            @app.head(f"/{path}")
            def handler():
                return expected_data
    
    response = await asgi_handler(app, handler_type, method, path, body=request_data)
    
    assert response["status"] == 200
    
    # HEAD shouldn't return body data
    if method == "HEAD":
        assert response["body"] is None or response["body"] == "" or response["body"] == b""
    else:
        assert response["body"] == expected_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_path_parameters_with_verb_methods(app, handler_type, is_async):
    """Test HTTP verb methods with path parameters."""
    test_id = "123"
    test_name = "test-item"
    expected_data = {"id": test_id, "name": test_name}
    
    if is_async:
        @app.get("/items/{item_id}/name/{item_name}")
        async def get_item(item_id, item_name):
            return {"id": item_id, "name": item_name}
    else:
        @app.get("/items/{item_id}/name/{item_name}")
        def get_item(item_id, item_name):
            return {"id": item_id, "name": item_name}
    
    response = await asgi_handler(app, handler_type, "GET", f"items/{test_id}/name/{test_name}")
    
    assert response["status"] == 200
    assert response["body"] == expected_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_query_parameters_with_verb_methods(app, handler_type, is_async):
    """Test HTTP verb methods with query parameters."""
    query_params = "?sort=asc&limit=10"
    expected_params = {"sort": "asc", "limit": "10"}
    
    if is_async:
        @app.get("/items")
        async def get_items():
            assert request.query_params == expected_params
            return {"params": request.query_params}
    else:
        @app.get("/items")
        def get_items():
            assert request.query_params == expected_params
            return {"params": request.query_params}
    
    response = await asgi_handler(app, handler_type, "GET", f"items{query_params}")
    
    assert response["status"] == 200
    assert response["body"]["params"] == expected_params


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_custom_status_code_with_verb_methods(app, handler_type, is_async):
    """Test HTTP verb methods with custom status codes."""
    expected_data = {"message": "Created successfully"}
    status_code = 201
    
    if is_async:
        @app.post("/create")
        async def create_resource():
            response = Response(content=expected_data)
            response.status_code = status_code
            return response
    else:
        @app.post("/create")
        def create_resource():
            response = Response(content=expected_data)
            response.status_code = status_code
            return response
    
    response = await asgi_handler(app, handler_type, "POST", "create")
    
    assert response["status"] == status_code
    assert response["body"] == expected_data


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_custom_headers_with_verb_methods(app, handler_type, is_async):
    """Test HTTP verb methods with custom headers."""
    expected_data = {"message": "Custom headers test"}
    custom_headers = {"X-Custom-Header": "test-value", "X-Another-Header": "another-value"}
    
    if is_async:
        @app.get("/custom-headers")
        async def get_with_headers():
            response = Response(content=expected_data)
            for key, value in custom_headers.items():
                response.headers[key] = value
            return response
    else:
        @app.get("/custom-headers")
        def get_with_headers():
            response = Response(content=expected_data)
            for key, value in custom_headers.items():
                response.headers[key] = value
            return response
    
    response = await asgi_handler(app, handler_type, "GET", "custom-headers")
    
    assert response["status"] == 200
    assert response["body"] == expected_data
    
    # Check that our custom headers are present (case-insensitive check)
    response_headers = {k.lower(): v for k, v in response["headers"].items()}
    for key, value in custom_headers.items():
        assert response_headers[key.lower()] == value
