"""Test that different HTTP methods on the same path route to different handlers."""

import pytest
from tests.test_asgi_app import asgi_handler


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_same_path_different_methods(app, handler_type, is_async):
    """Test that GET and POST on the same path route to different handlers."""
    
    # Register GET handler
    if is_async:
        @app.get("/users")
        async def get_users():
            return {"method": "GET", "message": "Get users handler"}
    else:
        @app.get("/users")
        def get_users():
            return {"method": "GET", "message": "Get users handler"}
    
    # Register POST handler on the same path
    if is_async:
        @app.post("/users")
        async def create_user():
            return {"method": "POST", "message": "Create user handler"}
    else:
        @app.post("/users")
        def create_user():
            return {"method": "POST", "message": "Create user handler"}
    
    # Test GET request
    get_response = await asgi_handler(app, handler_type, "GET", "users")
    assert get_response["status"] == 200
    assert get_response["body"]["method"] == "GET"
    assert get_response["body"]["message"] == "Get users handler"
    
    # Test POST request
    post_response = await asgi_handler(app, handler_type, "POST", "users", body={"name": "John"})
    assert post_response["status"] == 200
    assert post_response["body"]["method"] == "POST"
    assert post_response["body"]["message"] == "Create user handler"


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_same_path_multiple_methods(app, handler_type, is_async):
    """Test that multiple methods (GET, POST, PUT, DELETE) on the same path route correctly."""
    
    # Register all handlers on the same path
    if is_async:
        @app.get("/items/{item_id}")
        async def get_item(item_id):
            return {"method": "GET", "item_id": item_id}
        
        @app.post("/items/{item_id}")
        async def create_item(item_id):
            return {"method": "POST", "item_id": item_id}
        
        @app.put("/items/{item_id}")
        async def update_item(item_id):
            return {"method": "PUT", "item_id": item_id}
        
        @app.delete("/items/{item_id}")
        async def delete_item(item_id):
            return {"method": "DELETE", "item_id": item_id}
    else:
        @app.get("/items/{item_id}")
        def get_item(item_id):
            return {"method": "GET", "item_id": item_id}
        
        @app.post("/items/{item_id}")
        def create_item(item_id):
            return {"method": "POST", "item_id": item_id}
        
        @app.put("/items/{item_id}")
        def update_item(item_id):
            return {"method": "PUT", "item_id": item_id}
        
        @app.delete("/items/{item_id}")
        def delete_item(item_id):
            return {"method": "DELETE", "item_id": item_id}
    
    item_id = "123"
    
    # Test GET
    get_response = await asgi_handler(app, handler_type, "GET", f"items/{item_id}")
    assert get_response["status"] == 200
    assert get_response["body"]["method"] == "GET"
    assert get_response["body"]["item_id"] == item_id
    
    # Test POST
    post_response = await asgi_handler(app, handler_type, "POST", f"items/{item_id}", body={"data": "test"})
    assert post_response["status"] == 200
    assert post_response["body"]["method"] == "POST"
    assert post_response["body"]["item_id"] == item_id
    
    # Test PUT
    put_response = await asgi_handler(app, handler_type, "PUT", f"items/{item_id}", body={"data": "updated"})
    assert put_response["status"] == 200
    assert put_response["body"]["method"] == "PUT"
    assert put_response["body"]["item_id"] == item_id
    
    # Test DELETE
    delete_response = await asgi_handler(app, handler_type, "DELETE", f"items/{item_id}")
    assert delete_response["status"] == 200
    assert delete_response["body"]["method"] == "DELETE"
    assert delete_response["body"]["item_id"] == item_id
    
    # Test that wrong method returns 405 Method Not Allowed
    patch_response = await asgi_handler(app, handler_type, "PATCH", f"items/{item_id}")
    assert patch_response["status"] == 405


@pytest.mark.parametrize("handler_type, is_async", [
    ("asgi", True),
    ("asgi", False),
    ("lambda_v1", True),
    ("lambda_v1", False),
    ("lambda_v2", True),
    ("lambda_v2", False),
])
async def test_same_path_different_methods_order_independent(app, handler_type, is_async):
    """Test that handler order doesn't matter - POST registered before GET should still work."""
    
    # Register POST first
    if is_async:
        @app.post("/api/data")
        async def post_handler():
            return {"handler": "POST", "order": "first"}
        
        # Then register GET
        @app.get("/api/data")
        async def get_handler():
            return {"handler": "GET", "order": "second"}
    else:
        @app.post("/api/data")
        def post_handler():
            return {"handler": "POST", "order": "first"}
        
        @app.get("/api/data")
        def get_handler():
            return {"handler": "GET", "order": "second"}
    
    # Both should work regardless of registration order
    get_response = await asgi_handler(app, handler_type, "GET", "api/data")
    assert get_response["status"] == 200
    assert get_response["body"]["handler"] == "GET"
    
    post_response = await asgi_handler(app, handler_type, "POST", "api/data", body={"test": "data"})
    assert post_response["status"] == 200
    assert post_response["body"]["handler"] == "POST"


@pytest.mark.parametrize(
    "handler_type,    method,     expected_response", [
    #---------------------------------------------------------#
    # Test same path with different HTTP methods
    ("asgi",        "GET",      {"method": "GET", "action": "read"}),
    ("asgi",        "POST",     {"method": "POST", "action": "create"}),
    ("asgi",        "PUT",      {"method": "PUT", "action": "update"}),
    ("asgi",        "DELETE",   {"method": "DELETE", "action": "delete"}),
    ("asgi",        "PATCH",    {"method": "PATCH", "action": "partial_update"}),
    ("lambda_v1",   "GET",      {"method": "GET", "action": "read"}),
    ("lambda_v1",   "POST",     {"method": "POST", "action": "create"}),
    ("lambda_v1",   "PUT",      {"method": "PUT", "action": "update"}),
    ("lambda_v1",   "DELETE",   {"method": "DELETE", "action": "delete"}),
    ("lambda_v1",   "PATCH",    {"method": "PATCH", "action": "partial_update"}),
    ("lambda_v2",   "GET",      {"method": "GET", "action": "read"}),
    ("lambda_v2",   "POST",     {"method": "POST", "action": "create"}),
    ("lambda_v2",   "PUT",      {"method": "PUT", "action": "update"}),
    ("lambda_v2",   "DELETE",   {"method": "DELETE", "action": "delete"}),
    ("lambda_v2",   "PATCH",    {"method": "PATCH", "action": "partial_update"}),
])
async def test_same_path_different_methods_route_decorator(handler_type, app, method, expected_response):
    """Test that the same path can have different handlers for different HTTP methods."""

    # Register different handlers for the same path with different methods
    @app.route("/api/resource", methods="GET")
    async def get_handler():
        return {"method": "GET", "action": "read"}

    @app.route("/api/resource", methods="POST")
    async def post_handler():
        return {"method": "POST", "action": "create"}

    @app.route("/api/resource", methods="PUT")
    async def put_handler():
        return {"method": "PUT", "action": "update"}

    @app.route("/api/resource", methods="DELETE")
    async def delete_handler():
        return {"method": "DELETE", "action": "delete"}

    @app.route("/api/resource", methods="PATCH")
    async def patch_handler():
        return {"method": "PATCH", "action": "partial_update"}

    # Test the specific method
    body = None if method in ["GET", "DELETE"] else {"data": "test"}
    response = await asgi_handler(app, handler_type, method=method, path="api/resource", body=body)

    assert response["status"] == 200
    assert response["body"] == expected_response


@pytest.mark.parametrize(
    "handler_type,    wrong_method,   allowed_methods", [
    #---------------------------------------------------------#
    # Test that wrong method returns 405 with allowed methods
    ("asgi",        "OPTIONS",   ["GET", "POST", "PUT", "DELETE", "PATCH"]),
    ("asgi",        "HEAD",      ["GET", "POST", "PUT", "DELETE", "PATCH"]),
    ("lambda_v1",   "OPTIONS",   ["GET", "POST", "PUT", "DELETE", "PATCH"]),
    ("lambda_v1",   "HEAD",      ["GET", "POST", "PUT", "DELETE", "PATCH"]),
    ("lambda_v2",   "OPTIONS",   ["GET", "POST", "PUT", "DELETE", "PATCH"]),
    ("lambda_v2",   "HEAD",      ["GET", "POST", "PUT", "DELETE", "PATCH"]),
])
async def test_same_path_method_not_allowed(handler_type, app, wrong_method, allowed_methods):
    """Test that using an unregistered method on a path returns 405 Method Not Allowed."""

    # Register handlers for the same path with specific methods
    @app.route("/api/resource", methods="GET")
    async def get_handler():
        return {"method": "GET"}

    @app.route("/api/resource", methods="POST")
    async def post_handler():
        return {"method": "POST"}

    @app.route("/api/resource", methods="PUT")
    async def put_handler():
        return {"method": "PUT"}

    @app.route("/api/resource", methods="DELETE")
    async def delete_handler():
        return {"method": "DELETE"}

    @app.route("/api/resource", methods="PATCH")
    async def patch_handler():
        return {"method": "PATCH"}

    # Test that wrong method returns 405
    response = await asgi_handler(app, handler_type, method=wrong_method, path="api/resource")

    assert response["status"] == 405
