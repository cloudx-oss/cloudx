import pytest
from decimal import Decimal
import json
from typing import Dict, Any
import logging
from cloudx.asgi import Request, LocalRequest

@pytest.fixture
def basic_request_args():
    return {
        "method": "GET",
        "path": "/test/path",
        "headers": {"content-type": "application/json", "content-length": "100"},
        "body": json.dumps({"test": "data"}).encode(),
        "query_string": b"param1=value1&param2=value2",
        "scheme": "https",
        "server": ("localhost", 8000),
        "path_params": {"id": "123"},
        "metadata": {"source": "test"}
    }

@pytest.fixture
def local_request(basic_request_args):
    return LocalRequest(**basic_request_args)

@pytest.mark.parametrize(
    "method,      path,             headers,                body,         query_string,     scheme,         server,         path_params,     expected_request_id", [
    #-----------------------------------------------------------------------------------------------------------------------------------------------------------#
    ("GET",     "/test",    {},                         b"",                b"",            "http",     ("localhost", 80),      {},             None),
    ("POST",    "/submit",  {"content-length": "10"},   b'{"key":"value"}', b"key=value",   "https",    ("example.com", 443),   {},             None),
    ("PUT",     "/update",  {},                         None,               b"id=1",        "http",     ("127.0.0.1", 8080),    {"id": "1"},    None),
    ("DELETE",  "/delete",  {},                         b"",                b"",            "https",    ("myserver.com", 8443), {},             None),
    ("CONNECT", "/proxy",   {},                         b"",                b"",            "https",    ("localhost", 443),     {},             None),
    ("OPTIONS", "*",        {},                         b"",                b"",            "http",     ("localhost", 80),      {},             None),
    ])
def test_initialization(method, path, headers, body, query_string, scheme, server, path_params, expected_request_id):
    """Test initialization of LocalRequest with various inputs."""
    request = LocalRequest(
        method=method,
        path=path,
        headers=headers,
        body=body,
        query_string=query_string,
        scheme=scheme,
        server=server,
        path_params=path_params,
    )
    
    if method == "CONNECT":
        with pytest.raises(AttributeError) as ex:
            assert request.method == method
        assert ex.typename == "AttributeError"
        assert "is not supported" in ex.value.args[0]
    else:
        assert request.method == method
    
    assert request.path == path
    assert request.headers == headers
    assert request.body == (body if body is not None else b"")
    if query_string:
        assert request.query_params != {}
    else:
        assert request.query_params == {}
    assert request.url.startswith(scheme)

@pytest.mark.parametrize(
    "query_string,                                                                                      expected_params", [
    #------------------------------------------------------------------------------------------------------------------------------------------------------------------------#
    (b"arr[]=1&arr[]=2&obj[key]=value&special=a+b%20c&empty=&flag",                 {"arr[]": ["1", "2"], "obj[key]": "value", "special": "a b c", "empty": "", "flag": ""}),   # Array, object key, special characters, empty and flag params
    (b"",                                                                           {}),                                                                                        # Empty query string
    (b"=",                                                                          {"": ""}),                                                                                  # Single equals sign with no key or value
    (b"key=a=b=c",                                                                  {"key": "a=b=c"}),                                                                          # Multiple equals signs in a single key-value pair
    (b"key=&key=&key=",                                                             {"key": ["", "", ""]}),                                                                     # Repeated empty values
    (b"key=value&key=&key=other",                                                   {"key": ["value", "", "other"]}),                                                           # Mixed empty and non-empty values
    (b"key=a+b+c",                                                                  {"key": "a b c"}),                                                                          # Plus signs in values interpreted as spaces
    (b"key%20name=value",                                                           {"key name": "value"}),                                                                     # Spaces in parameter names
    (b"key=%21%40%23%24%25%5E%26*%28%29",                                           {"key": "!@#$%^&*()"}),                                                                     # Special characters in values
    (b"prefix.a=1&prefix.b=2",                                                      {"prefix.a": "1", "prefix.b": "2"}),                                                        # Multiple parameters with same prefix
    (b"a[b][c][d]=value",                                                           {"a[b][c][d]": "value"}),                                                                   # Deep nested parameter names
    (b"name=%E6%B5%8B%E8%AF%95&emoji=%F0%9F%8C%9F&mixed=test%E6%B5%8B%E8%AF%95",    {"name": "测试", "emoji": "🌟", "mixed": "test测试"}),                                        # Unicode characters
    (b"key=%2",                                                                     {"key": "%2"}),                                                                             # Incomplete percent encoding
    (b"key=%ZZ",                                                                    {"key": "%ZZ"}),                                                                            # Invalid percent encoding
    (b"=value",                                                                     {"": "value"}),                                                                             # Missing key
    (b"a=1&&b=2",                                                                   {"a": "1", "b": "2"}),                                                                      # Multiple consecutive ampersands
    (b"valid=%20&invalid=%2Z",                                                      {"valid": " ", "invalid": "%2Z"}),                                                          # Mixed valid and invalid encodings
    (b"color=red&color=blue&color=green",                                           {"color": ["red", "blue", "green"]}),                                                       # Repeated keys with multiple values
    (b"count=1&count=2&single=3",                                                   {"count": ["1", "2"], "single": "3"}),                                                      # Numeric query parameters
    (b"param1=value1&param2=value2",                                                {"param1": "value1", "param2": "value2"}),                                                  # Simple key-value pairs
    (b"key=",                                                                       {"key": ""}),                                                                               # Key with empty value
    (b"key=value&key=another",                                                      {"key": ["value", "another"]}),                                                             # Duplicate keys with multiple values
    (b"spaces=this+is+a+test",                                                      {"spaces": "this is a test"}),                                                              # Plus sign interpreted as space
    (b"longquery=" + b"a" * 10000,                                                  {"longquery": "a" * 10000}),                                                                # Very long query value
    (b"malformed=%ZZ",                                                              {"malformed": "%ZZ"}),                                                                      # Malformed percent encoding
    (b"encoded=Hello%20World",                                                      {"encoded": "Hello World"}),                                                                # Encoded space in value
    ])
def test_query_params_parsing(query_string, expected_params):
    """Test parsing of query parameters with various scenarios."""
    request = LocalRequest(
        method="GET",
        path="/test",
        headers={},
        body=None,
        query_string=query_string,
        scheme="http",
        server=("localhost", 80),
        path_params={}
    )
    assert request.query_params == expected_params

@pytest.mark.parametrize(
    "metadata,                                                              expected_request_id",[
    #------------------------------------------------------------------------#
    ({"context": type("MockContext", (), {"aws_request_id": "aws-id"})()},      "aws-id"),
    ({"context": type("MockContext", (), {"aws_request_id": None})()},          None),
    ({},                                                                        None),
    ])
def test_request_id_generation(metadata, expected_request_id):
    """Test request ID generation."""
    request = LocalRequest(
        method="GET",
        path="/test",
        headers={},
        body=None,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={},
        metadata=metadata
    )
    assert request.request_id == (expected_request_id if expected_request_id else request.request_id)

@pytest.mark.parametrize(
    "headers,                                       body,                           expected_json",[
    #--------------------------------------------------------------------------------------------------------#
    ({"content-type": "application/json"},      b'{"key":"value"}',             {"key": "value"}),
    ({"content-type": "application/json"},      b"invalid json",                None),
    ({},                                        b'{"key":"value"}',             {"key": "value"}),
    ({"content-type": "application/json"},      b"",                            None),
    ({"content-type": "application/json"},      b'{"nested":{"key":"value"}}',  {"nested": {"key": "value"}}),
    ])
def test_json_parsing(headers, body, expected_json):
    """Test JSON parsing from request body."""
    request = LocalRequest(
        method="POST",
        path="/test",
        headers=headers,
        body=body,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={}
    )
    assert request.json == expected_json

@pytest.mark.parametrize(
    "headers,                                                              expected_content_type", [
    #------------------------------------------------------------------------------------------------------------------#
    ({"content-type": "application/json"},                                  "application/json"),            # Simple content type
    ({"content-type": "text/html; charset=utf-8"},                          "text/html; charset=utf-8"),    # Content type with charset
    # Different case variations for the same header
    ({"content-type": "text/plain"},                                        "text/plain"),
    ({"Content-Type": "text/plain"},                                        "text/plain"),
    ({"CONTENT-TYPE": "text/plain"},                                        "text/plain"),
    ({"Content-type": "text/plain"},                                        "text/plain"),
    ({"content-Type": "text/plain"},                                        "text/plain"),
    ({"Content-Type": "text/plain"},                                        "text/plain"),
    # Multiple headers with different cases (should use first one found)
    ({"content-type": "text/plain", "Content-Type": "application/json"},    "text/plain"),
    # Complex content type
    ({"content-type": "multipart/form-data; boundary=something"},           "multipart/form-data; boundary=something"),
    ({}, ""), # No matching header in any case
    ])
def test_content_type(headers, expected_content_type):
    """Test content type property."""
    request = LocalRequest(
        method="GET",
        path="/test",
        headers=headers,
        body=None,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={}
    )
    assert request.content_type == expected_content_type

@pytest.mark.parametrize(
    "body,                                                      expected_form",[
    #------------------------------------------------------------------------------------#
    (b"field1=value1&field2=value2",            {"field1": "value1", "field2": "value2"}),
    (b"",                                       None),
    (b"invalid=form",                           {"invalid": "form"}),
    ])
def test_form_data_parsing(body, expected_form):
    """Test parsing of form data from request body."""
    headers = {"content-type": "application/x-www-form-urlencoded"}
    if b"boundary" in body:
        headers = {"content-type": "multipart/form-data; boundary=boundary"}

    request = LocalRequest(
        method="POST",
        path="/test",
        headers=headers,
        body=body,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={}
    )
    assert request.form == expected_form

@pytest.mark.parametrize(
    "path,                    query_string,             expected_full_path", [
    #-------------------------------------------------------------------------------------------------#
    ("/test",                   b"",                        "/test"),                                   # Basic path
    ("/test",                   b"key=value",               "/test?key=value"),                         # With query parameters
    ("/api/v1/resources",       b"sort=desc&limit=10",      "/api/v1/resources?sort=desc&limit=10"),    # With multiple query parameters
    ("/path with spaces",       b"key=value+with+spaces",   "/path with spaces?key=value+with+spaces"),
    ("/simple",                 b"",                        "/simple"),
    ("/path/with/segments",     b"",                        "/path/with/segments"),
    ("/",                       b"",                        "/"),
    ("/path/",                  b"",                        "/path/"),
    ("/path//double/slash",     b"",                        "/path//double/slash"),
    ("/path/with spaces",       b"",                        "/path/with spaces"),
    ("/path/with%20encoding",   b"",                        "/path/with%20encoding"), 
    ])
def test_full_path(path, query_string, expected_full_path):
    """Test full path construction."""
    request = LocalRequest(
        method="GET",
        path=path,
        headers={},
        body=None,
        query_string=query_string,
        scheme="http",
        server=("localhost", 80),
        path_params={}
    )
    assert request.full_path == expected_full_path

@pytest.mark.parametrize(
    "scheme,        server,                 path,                       query_string,                                                   expected_url", [
    #-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------#
    ("http",    ("localhost", 80),      "/test",                    b"",                                                    "http://localhost:80/test"),                                                                # Basic URL
    ("https",   ("example.com", 8443),  "/test",                    b"",                                                    "https://example.com:8443/test"),                                                           # HTTPS with custom port
    ("https",   ("example.com", 443),   "/test",                    b"key=value",                                           "https://example.com:443/test?key=value"),                                                  # With query parameters
    ("http",    ("127.0.0.1", 8080),    "/test",                    b"param1=value1&param2=value2",                         "http://127.0.0.1:8080/test?param1=value1&param2=value2"),                                  # With query parameters
    ("http",    ("localhost", 80),      "/test/special chars",      b"key=value+with+spaces",                               "http://localhost:80/test/special chars?key=value+with+spaces"),                            # With special characters in path and query (using + for spaces)
    ("http",    ("localhost", 80),      "/test/special%20chars",    b"key=value%20with%20spaces",                           "http://localhost:80/test/special%20chars?key=value+with+spaces"),                          # With explicitly URL-encoded spaces (%20)
    ("http",    ("localhost", 80),      "/test/special chars",      b"key1=value%20with%20spaces&key2=value+with+spaces",   "http://localhost:80/test/special chars?key1=value+with+spaces&key2=value+with+spaces"),    # With mix of encoded spaces and plus signs
    ])
def test_url_construction(scheme, server, path, query_string, expected_url):
    """Test full URL construction."""
    request = LocalRequest(
        method="GET",
        path=path,
        headers={},
        body=None,
        query_string=query_string,
        scheme=scheme,
        server=server,
        path_params={}
    )
    assert request.url == expected_url

@pytest.mark.parametrize(
    "headers,                   expected_length", [
    #-------------------------------------------#
    ({},                                0),     # No content-length header
    ({"content-length": "100"},         100),   # Explicit content-length
    ({"content-length": "0"},           0),     # Zero content-length
    ({"content-length": "invalid"},     0),     # Invalid content-length (should return 0)
    ({"Content-Length": "50"},          50),    # Mixed case header
    ])
def test_content_length_property(headers, expected_length):
    """Test content length with various scenarios."""
    request = LocalRequest(
        method="GET",
        path="/",
        headers=headers,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={},
        body=None
    )
    assert request.content_length == expected_length

@pytest.mark.parametrize(
    "headers", [
    #-------------------------------------------------------------------------------------------------------#
    {},                                                                                                     # Empty headers
    {"content-type": "application/json"},                                                                   # Single header
    {"content-type": "application/json", "authorization": "Bearer token", "user-agent": "test-client"},     # Multiple headers
    {"Content-Type": "application/json", "Authorization": "Bearer token", "accept": "application/json"},    # Headers with varying case
    {"x-custom-header": "value with spaces", "another-header": "value,with,commas"},                        # Headers with special characters
    ])
def test_headers_property(headers):
    """Test headers property with various header combinations and immutability."""
    request = LocalRequest(
        method="GET",
        path="/",
        headers=headers,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={},
        body=None
    )
    assert request.headers == headers  # Values should match
    assert request.headers is not headers  # Should be a different object

    # Test immutability
    headers_copy = request.headers
    headers_copy["new-header"] = "value"
    assert "new-header" not in request.headers  # Original headers should be unchanged
    assert request.headers == headers  # Values should remain unchanged

@pytest.mark.parametrize(
    "body,                                                                      expected_json", [
    #-------------------------------------------------------------------------------------------------------------------#
    (json.dumps({"key": "value"}).encode(),                             {"key": "value"}),                              # Simple JSON object
    (json.dumps([1, 2, 3]).encode(),                                    [1, 2, 3]),                                     # Array
    (json.dumps({"a": {"b": "c"}}).encode(),                            {"a": {"b": "c"}}),                             # Nested structure
    (json.dumps({}).encode(),                                           {}),                                            # Empty object
    (json.dumps([]).encode(),                                           []),                                            # Empty array
    (b"invalid json",                                                   None),                                          # Invalid JSON
    (b"",                                                               None),                                          # Empty body
    (None,                                                              None),                                          # None body
    (json.dumps({"num": 123, "bool": True, "float": 1.23}).encode(),    {"num": 123, "bool": True, "float": 1.23}),     # Numbers and booleans
    ])
def test_json_property(body, expected_json):
    """Test JSON parsing with various JSON payloads"""
    request = LocalRequest(
        method="POST",
        path="/",
        headers={"content-type": "application/json"},
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={},
        body=body
    )
    assert request.json == expected_json

@pytest.mark.parametrize(
    "body,                                                          headers,                              expected_text", [
    #---------------------------------------------------------------------------------------------------------------------------#
    (b"{'test': 'data'}",                               {"content-type": "application/json"},           "{'test': 'data'}"),    # Valid text content
    (bytes([0x00, 0x01, 0x02, 0x03]),                   {"content-type": "application/octet-stream"},   None),                  # Binary data
    (b"\xff\xfe\xfd",                                   {},                                             None),                  # Invalid UTF-8 data
    (b"",                                               {},                                             None),                  # Empty body
    (None,                                              {},                                             None),                  # None body
    (b"Hello, World!",                                  {"content-type": "text/plain"},                 "Hello, World!"),       # Plain text body
    ])
def test_text_property(body, headers, expected_text):
    """Test text content retrieval and edge cases."""
    request = LocalRequest(
        method="POST",
        path="/",
        headers=headers,
        body=body,
        query_string=b"",
        scheme="http",
        server=("localhost", 8000),
        path_params={}
    )
    assert request.text == expected_text

@pytest.mark.parametrize(
    "body,headers,expected_body,expected_text,expected_json", [
    #---------------------------------------------------------------------------------------------------------------------------------------------------#
    (b"\x00\x01\x02\x03\x04",   {"content-type": "application/octet-stream"},   b"\x00\x01\x02\x03\x04",    None,                   None),              # Binary data
    (b"{'test': 'data'}",       {"content-type": "application/json"},           b"{'test': 'data'}",        "{'test': 'data'}",     None),              # Invalid JSON format
    (b'{"key": "value"}',       {"content-type": "application/json"},           b'{"key": "value"}',        "{'key': 'value'}",     {"key": "value"}),  # Valid JSON
    (b"Hello, World!",          {"content-type": "text/plain"},                 b"Hello, World!",           "Hello, World!",        None),              # Plain text
    (b"",                       {},                                             b"",                        None,                   None),              # Empty body
    (None,                      {},                                             b"",                        None,                   None),              # None body
    ])
def test_binary_body(body, headers, expected_body, expected_text, expected_json):
    """Test handling of various body data including binary, text, and JSON."""
    request = LocalRequest(
        method="POST",
        path="/binary",
        headers=headers,
        body=body,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={}
    )
    assert request.body == expected_body
    assert request.text == expected_text  # Decoded string if valid, None otherwise
    assert request.json == expected_json  # Parsed JSON if valid, None otherwise

@pytest.mark.parametrize(
    "method", [
    #-----------------------------------------------------------------#
    "GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "TRACE"
    ])
def test_method_property(method):
    """Test method property with all HTTP methods"""

    request = LocalRequest(
        method=method,
        path="/",
        headers={},
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={},
        body=None
    )
    if method == "TRACE":
        with pytest.raises(AttributeError) as ex:
            assert request.method == method
        assert ex.typename == "AttributeError"
        assert "is not supported" in ex.value.args[0]
    else:
        assert request.method == method

def test_multipart_form_data():
    """Test handling of multipart form data"""
    boundary = "boundary123"
    form_data = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="field1"\r\n\r\n'
        "value1\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="field2"\r\n\r\n'
        "value2\r\n"
        f"--{boundary}--\r\n"
    ).encode()

    request = LocalRequest(
        method="POST",
        path="/upload",
        headers={"content-type": f"multipart/form-data; boundary={boundary}"},
        body=form_data,
        query_string=b"",
        scheme="http",
        server=("localhost", 80),
        path_params={}
    )
    assert request.body == form_data
    assert request.content_type.startswith("multipart/form-data")

def test_decimal_metadata():
        """Test handling of Decimal values in metadata"""
        metadata = {
            "value": Decimal("123.45"),
            "nested": {"price": Decimal("67.89")}
        }
        request = LocalRequest(
            method="GET",
            path="/",
            headers={},
            body=None,
            query_string=b"",
            scheme="http",
            server=("localhost", 80),
            path_params={},
            metadata=metadata
        )
        assert isinstance(request.metadata["value"], Decimal)
        assert isinstance(request.metadata["nested"]["price"], Decimal)

def test_request_singleton():
    """Test that Request is a singleton"""
    request1 = Request()
    request2 = Request()
    assert request1 is request2

def test_request_context(local_request):
    """Test request context management"""
    request = Request()
    token = request._set(local_request)
    
    try:
        assert request.method == local_request.method
        assert request.path == local_request.path
        assert request.headers == local_request.headers
        assert request.body == local_request.body
        assert request.query_params == local_request.query_params
        assert request.path_params == local_request.path_params
        assert request.json == local_request.json
        assert request.url == local_request.url
        assert request.content_length == 100
        assert request.content_type == "application/json"
        assert request.request_id == local_request.request_id
        assert request.metadata == local_request.metadata
    finally:
        request._reset(token)

def test_request_logging_filter(local_request):
    """Test that request ID is added to log records"""
    request = Request()
    token = request._set(local_request)
    
    try:
        logger = logging.getLogger()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=1,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        # Get the first filter (should be our SessionIDFilter)
        filter = logger.filters[0]
        filter.filter(record)
        
        assert hasattr(record, "request_id")
        assert record.request_id == local_request.request_id
    finally:
        request._reset(token)

def test_source_property(local_request):
    """Test the source property"""
    request = Request()
    token = request._set(local_request)
    
    try:
        assert request.source == "test"
    finally:
        request._reset(token)

def test_attributes_property(basic_request_args):
    """Test the attributes property"""
    message_attributes = {"attr1": "value1"}
    basic_request_args["metadata"] = {
        "event": {"messageAttributes": message_attributes}
    }
    local_request = LocalRequest(**basic_request_args)
    
    request = Request()
    token = request._set(local_request)
    
    try:
        assert request.attributes == message_attributes
    finally:
        request._reset(token)
