import pytest
import json
from decimal import Decimal
from cloudx.asgi import Response, ClientErrors, ServerErrors
from datetime import datetime

@pytest.fixture
def basic_scope():
    return {
        "type": "http",
        "method": "GET",
        "scheme": "http",
        "server": ("testserver", 80),
        "path": "/",
        "headers": [],
        "extra": {}
    }

@pytest.mark.parametrize(
    "content,                expected_type, expected_length", [
    #-------------------------------------------------------#
    ({"str": "x" * 100000},     bytes,          100000),    # Large content with bigger strings
    ({"next": {}},              bytes,          0),         # Nested content (simplified)
    ])
def test_content_handling(content, expected_type, expected_length):
    """Test handling of large and nested content"""
    response = Response(content)
    assert isinstance(response.body, expected_type)
    if isinstance(content, dict):  # Check length for large content
        assert len(response.body) > expected_length

@pytest.mark.parametrize(
    "content,                       expected_body", [
    #-------------------------------------------------------#
    ('{"invalid": json"""',     b'{"invalid": json"""'),    # Invalid JSON string
    (object(),                  b"<object object at"),      # Generic object
    (Exception("test error"),   b"test error"),             # Exception object
    (lambda x: x,               b"<function"),              # Function object
    (b"\x80abc",                b"\x80abc"),                # Invalid UTF-8 bytes
    (Decimal("123.456"),        b"123.456"),                # Decimal number
    ([None, True, False],       b"[null, true, false]"),    # Mixed JSON values
    (type('TestClass', (), {}), b"<class '"),               # Dynamic class
    ])
def test_edge_case_content(content, expected_body):
    """Test edge cases for content handling"""
    response = Response(content)
    assert response.body.startswith(expected_body), f"Failed for content: {content}"

@pytest.mark.parametrize(
    "initial_content,    updated_content,  expected_type", [
    #-----------------------------------------------------------#
    ("initial",         {"key": "value"},   "text/plain"),      # Test changing content after initialization
    ("initial",         [1, 2, 3],          "text/plain"),      # Test list assignment
    ("initial",         None,               "text/plain"),      # Test None assignment
    ])
def test_content_mutation(initial_content, updated_content, expected_type):
    """Test changing content after initialization"""
    response = Response(initial_content)
    assert response.content == initial_content

    # Change to a new content type
    response.content = updated_content
    assert response.content == updated_content
    assert response.content_type == expected_type  # Content-type shouldn"t auto-update

@pytest.mark.parametrize(
    "content,     status_code,   content_type,    headers,                  expected_body,            expected_text", [
    #---------------------------------------------------------------------------------------------------------------------------#
    ("test content",    200,    "text/plain",       {},                     b"test content",        "test content"),            # Test initialization with default values
    ({'data': 'test'},  201,    'application/json', {'X-Custom': 'value'},  b'{"data": "test"}',    '{\n  "data": "test"\n}'),  # Test with all parameters
    (None,              200,    "text/plain",       {},                     b"",                    ""),                        # Test with None content
    ("",                200,    "text/plain",       {},                     b"",                    "")                         # Test with empty content
    ])
def test_response_initialization(content, status_code, content_type, headers, expected_body, expected_text):
    """Test Response initialization with various values"""
    response = Response(content, status_code=status_code, headers=headers, content_type=content_type)
    
    # Compare body in JSON format for JSON content
    if content and isinstance(content, dict):
        actual_body = json.loads(response.body.decode("utf-8"))
        expected_body = json.loads(expected_body.decode("utf-8"))
        assert actual_body == expected_body
    else:
        assert response.body == expected_body

    assert response.status_code == status_code
    assert response.content == content
    assert response.content_type == content_type
    assert response.headers == headers
    assert response.text == expected_text

@pytest.mark.parametrize(
    "content,               expected_type", [
    #-----------------------------------------#
    ({"key": "value"},  "application/json"),
    ([1, 2, 3],         "application/json"),
    (42,                "application/json"),
    (3.14,              "application/json"),
    (True,              "application/json"),
    (Decimal("10.5"),   "application/json"),
    (b"binary data",    "application/octet-stream"),
    ("plain text",      "text/plain"),
    (None,              "application/json")
    ])
def test_content_type_inference(content, expected_type):
    """Test content type inference for different content types"""
    response = Response(content)
    assert response.content_type == expected_type, f"Failed for content: {content}"

@pytest.mark.parametrize(
    "content,               expected_body", [
    #---------------------------------------#
    ({"key": "value"},  b'{"key": "value"}'),
    ([1, 2, 3],         b"[1, 2, 3]"),
    (42,                b"42"),
    (3.14,              b"3.14"),
    (True,              b"true"),
    (False,             b"false"),
    (Decimal("10.5"),   b"10.5"),
    (b"binary data",    b"binary data"),
    ("plain text",      b"plain text"),
    (None,              b"null")
    ])
def test_body_conversion(content, expected_body):
    """Test body property converts content correctly"""
    response = Response(content)
    assert response.body == expected_body, f"Failed for content: {content}"

@pytest.mark.parametrize(
    "content,               expected_text", [
    #--------------------------------------------#
    ({"key": "value"},  '{\n  "key": "value"\n}'),
    ([1, 2, 3],         "[\n  1,\n  2,\n  3\n]"),
    (42,                "42"),
    (3.14,              "3.14"),
    (True,              "true"),
    (False,             "false"),
    (Decimal("10.5"),   "10.5"),
    ("plain text",      "plain text"),
    (None,              "")
    ])
def test_text_conversion(content, expected_text):
    """Test text property converts content correctly"""
    response = Response(content)
    assert response.text == expected_text, f"Failed for content: {content}"

@pytest.mark.parametrize(
    "content,               expected_json", [
    #----------------------------------------#
    ({"key": "value"},      {"key": "value"}),
    ([1, 2, 3],             [1, 2, 3]),
    (42,                    42),
    (3.14,                  3.14),
    (True,                  True),
    (False,                 False),
    (Decimal("10.5"),       10.5),
    ('{"key": "value"}',    {"key": "value"}),
    (None,                  None)
    ])
def test_json_conversion(content, expected_json):
    """Test json property converts content correctly"""
    response = Response(content)
    assert response.json == expected_json, f"Failed for content: {content}"

@pytest.mark.parametrize(
    "status_code,   expected_description", [
    #---------------------------------------#
    (-1,            "Unknown Status"),      # Negative status code
    (0,             "Unknown Status"),      # Zero status code
    (99,            "Unknown Status"),      # Too low status code
    (600,           "Unknown Status"),      # Too high status code
    (999999,        "Unknown Status"),      # Very large status code
    ])
def test_status_code_edge_cases(status_code, expected_description):
    """Test edge cases for status codes"""
    response = Response("test", status_code=status_code)
    assert response.status_code == status_code
    assert Response.description(status_code) == expected_description

@pytest.mark.parametrize(
    "content,       expected_length", [
    #-----------------------------------#
    ("simple string",   13),
    ({"key": "value"},  16),    # {"key": "value"}
    ([1, 2, 3],         9),     # [1,2,3]
    (None,              4),
    (b"binary data",    11),
    ("",                0),
    ("🌟",              4),     # Unicode character
    ])
def test_content_length_calculation(content, expected_length):
    """Test content length calculation for different types"""
    response = Response(content)
    assert response.content_length == expected_length, f"Failed for content: {content}"

@pytest.mark.parametrize(
    "header,        value", [
    #-----------------------------#
    ("X-Empty",     ""),
    ("X-Long",      "x" * 8192),  # RFC suggests 8KB limit
    ("X-Special",   "!@#$%^&*()"),
    ("X-Unicode",   "🌟🎉"),
    ])
def test_header_value_edge_cases(header, value):
    """Test header value edge cases"""
    response = Response("test")
    response.add_header(header, value)
    assert response.headers[header] == value

def test_header_management():
    """Test header management methods"""
    response = Response("test")
    
    # Test adding single header
    response.add_header("X-Test", "value")
    assert response.headers["X-Test"] == "value"
    
    # Test adding multiple headers
    new_headers = {"X-More": "more", "X-Extra": "extra"}
    response.add_headers(new_headers)
    assert response.headers["X-More"] == "more"
    assert response.headers["X-Extra"] == "extra"
    
    # Test header property setter
    response.headers = {"X-New": "new"}
    assert response.headers == {"X-New": "new"}

@pytest.mark.asyncio
async def test_asgi_call(basic_scope):
    """Test ASGI protocol compliance"""
    response = Response(
        content={"message": "test"},
        headers={"X-Test": "value"}
    )
    
    sent_messages = []
    
    async def send(message):
        sent_messages.append(message)
        
    async def receive():
        return {"type": "http.request"}
    
    await response(basic_scope, receive, send)
    
    assert len(sent_messages) == 2
    assert sent_messages[0]["type"] == "http.response.start"
    assert sent_messages[0]["status"] == 200
    assert (b"content-type", b"application/json") in sent_messages[0]["headers"]
    assert (b"X-Test", b"value") in sent_messages[0]["headers"]
    
    assert sent_messages[1]["type"] == "http.response.body"
    assert sent_messages[1]["body"] == b'{"message": "test"}'
    assert sent_messages[1]["more_body"] is False

@pytest.mark.parametrize(
    "initial_status_code,   new_status_code,    expected_status_line", [
    #------------------------------------------------------------------------#
    (200,                       404,                "404 Not Found"),
    (404,                       500,                "500 Internal Server Error"),
    (500,                       200,                "200 OK"),
    ])
def test_status_code_mutation(initial_status_code, new_status_code, expected_status_line):
    """Test changing status code after initialization"""
    response = Response("test", status_code=initial_status_code)
    assert response.status_code == initial_status_code
    
    response.status_code = new_status_code
    assert response.status_code == new_status_code
    assert response.status_line == expected_status_line

@pytest.mark.parametrize(
    "initial_content,       initial_content_type,   new_content_type", [
    #------------------------------------------------------------------------#
    ({"data": "test"},      "application/json",     "text/html"),
    ({"data": "test"},      "application/json",     "application/xml"),
    ({"message": "hello"},  "application/json",     "text/plain"),
    ])
def test_content_type_mutation(initial_content, initial_content_type, new_content_type):
    """Test changing content type after initialization"""
    response = Response(initial_content)
    assert response.content_type == initial_content_type
    
    response.content_type = new_content_type
    assert response.content_type == new_content_type

@pytest.mark.parametrize(
    "error_code,            expected_status_code,   expected_content", [
    #------------------------------------------------------------------#
    ("not_found",           404,                    "Not Found"),
    ("method_not_allowed",  405,                    "Method Not Allowed")
    ])
def test_client_errors(error_code, expected_status_code, expected_content):
    """Test 404 and 405 responses for ClientErrors"""
    if error_code == "not_found":
        handler = ClientErrors.not_found()
        response = handler()
    elif error_code == "method_not_allowed":
        allowed_methods = ["GET", "POST"]
        handler = ClientErrors.method_not_allowed(allowed_methods)
        response = handler()
    
    assert response.status_code == expected_status_code
    assert response.content == expected_content
    assert response.content_type == "text/plain"

@pytest.mark.parametrize(
    "allowed_methods,   expected_allow_header", [
    #-------------------------------------------#
    (["GET", "POST"],   b"GET, POST"),
    ])
def test_method_not_allowed_headers(allowed_methods, expected_allow_header):
    """Test method not allowed headers"""
    handler = ClientErrors.method_not_allowed(allowed_methods)
    response = handler()
    
    response_headers = response.headers if isinstance(response.headers, list) else []
    assert any(name == b"Allow" and value == expected_allow_header for name, value in response_headers)

@pytest.mark.asyncio
async def test_handle_4xx(basic_scope):
    """Test generic 4xx error handler"""
    async def receive():
        return {"type": "http.request"}
    
    sent_messages = []
    async def send(message):
        sent_messages.append(message)
    
    await ClientErrors.handle_4xx(
        scope=basic_scope,
        receive=receive,
        send=send,
        error_code=400
    )
    
    assert len(sent_messages) == 2
    assert sent_messages[0]["status"] == 400
    assert b"Bad Request" in sent_messages[1]["body"]

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error_code, expected_status_code,      expected_body", [
    #------------------------------------------------------------#
    (500,               500,            b"Internal Server Error"),
    ])
async def test_handle_5xx(error_code, expected_status_code, expected_body, basic_scope):
    """Test generic 5xx error handler"""
    async def receive():
        return {"type": "http.request"}
    
    sent_messages = []
    async def send(message):
        sent_messages.append(message)
    
    await ServerErrors.handle_5xx(
        scope=basic_scope,
        receive=receive,
        send=send,
        error_code=error_code
    )
    
    assert len(sent_messages) == 2
    assert sent_messages[0]["status"] == expected_status_code
    assert expected_body in sent_messages[1]["body"]

@pytest.mark.parametrize(
    "status_code,   expected_description", [
    #-----------------------------------------------#
    (200,                   "OK"),
    (201,                   "Created"),
    (404,                   "Not Found"),
    (500,                   "Internal Server Error"),
    (999,                   "Unknown Status")
    ])
def test_status_description(status_code, expected_description):
    """Test status code description lookup"""
    assert Response.description(status_code) == expected_description

def test_datetime_conversion():
    """Test datetime objects are properly serialized"""
    dt = datetime(2023, 1, 1, 0, 0)
    
    # Test simple datetime
    response = Response(dt)
    assert response.body == b'"2023-01-01T00:00:00"'
    assert response.json == dt.isoformat()  # json property returns the ISO formatted string
    
    # Test datetime in dictionary
    response = Response({"date": dt})
    assert response.body == b'{"date": "2023-01-01T00:00:00"}'
    assert isinstance(response.json["date"], datetime)  # json property preserves the datetime object
    assert response.json["date"] == dt
    
    # Test datetime in list
    response = Response([dt])
    assert response.body == b'["2023-01-01T00:00:00"]'
    assert isinstance(response.json[0], datetime)  # json property preserves the datetime object
    assert response.json[0] == dt
