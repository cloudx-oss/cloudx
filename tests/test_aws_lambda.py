import os
import json
import gzip
import pytest
from decimal import Decimal
from cloudx import request, Response

@pytest.mark.parametrize(
    "handler_response", [
    #----------------------------------------------------------------------------------------#
    ("simple string"),
    ({"key": "value", "nested": {"key2": "value2"}}), 
    ([1, 2, 3]), 
    (b"binary data"), 
    (True), 
    (None),
    (5), 
    (1.2), 
    (Decimal("0.2")),
    (Response(content="simple string")), 
    (Response(content={"key": "value", "nested": {"key2": "value2"}})),
    (Response(content=[1, 2, 3])), 
    (Response(content=b"binary data")), 
    (Response(content=True)), 
    (Response(content=None)), 
    (Response(content=5)), 
    (Response(content=1.2)), 
    (Response(Decimal("0.2"))),
    ])
def test_response_values(app, handler_response):
    """Test different response values."""
        
    @app.aws.on_lambda_trigger()
    async def test_handler():
        return handler_response

    event = None
    context = {}
    response = app.aws_lambda_handler(event, context)
    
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

    assert response["statusCode"] == 200
    if isinstance(handler_response, Response):
        expected_response = float(handler_response._content) if isinstance(handler_response._content, Decimal) else handler_response._content
        assert response_body == expected_response
    else:
        expected_response = float(handler_response) if isinstance(handler_response, Decimal) else handler_response
        assert response_body == expected_response
    
@pytest.mark.parametrize(
    "handler_request", [
    #------------------------------------------------------------------------#
    ("simple string"), 
    ({"key": "value", "nested": {"key2": "value2"}}), 
    ([1, 2, 3]),
    (b"binary data"), 
    (True), 
    (None), 
    (5), 
    (1.2),
    ])
def test_request_values(app, handler_request):
    """Test different request values."""
        
    @app.aws.on_lambda_trigger()
    def test_handler():
        if isinstance(handler_request, (dict, list)):
            assert request.json == handler_request
        elif isinstance(handler_request, bytes):
            assert request.body == handler_request
        elif handler_request is None: 
            assert request.body == b""
        else:
            assert request.text == str(handler_request)
        return True
    
    event = handler_request
    context = {}
    response = app.aws_lambda_handler(event, context)
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == True

@pytest.mark.parametrize(
    "payload", [
    #----------------------------------------------------------------------------------------------#
    ("simple string"), 
    (json.dumps({"key": "value", "nested": {"key2": "value2"}})),
    ])
def test_compressed_request(app, payload):
    """Test compressed request payloads."""
        
    @app.aws.on_lambda_trigger()
    def test_handler():
        decompressed_data = gzip.decompress(request.body).decode("utf-8")
        assert decompressed_data == payload
        return True

    compressed_data = gzip.compress(payload.encode("utf-8"))    
    
    event = compressed_data
    context = {}
    response = app.aws_lambda_handler(event, context)
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == True

@pytest.mark.parametrize(
    "payload,                                                           encoded_response", [
    #-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------#
    ("simple string",                                                b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00"), 
    (json.dumps({"key": "value", "nested": {"key2": "value2"}}),     b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00"),
    ("simple string",                                                Response(content=b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00")), 
    (json.dumps({"key": "value", "nested": {"key2": "value2"}}),     Response(content=b"\x1f\x8b\x08\x00[k\x82g\x02\xff\xabV\xcaN\xadT\xb2RP*K\xcc)MU\xd2QP\xcaK-.IM\x01\nU\x83\xa4\x8c\xe0rFJ\xb5\xb5\x00s\xf0\xb4\x07.\x00\x00\x00")),
    ])
def test_compressed_response(app, payload, encoded_response):
    """Test compressed response payloads."""
        
    @app.aws.on_lambda_trigger()
    def test_handler():
        return encoded_response
    
    event = None
    context = {}
    response = app.aws_lambda_handler(event, context)
    assert response["statusCode"] == 200
    decompressed_data = gzip.decompress(response["body"]).decode("utf-8")
    assert decompressed_data == payload

@pytest.mark.parametrize(
    "payload", [
    #------------------------#
    (b"a" * 10000),          # Large payload
    (b"{'key': 'value'}"),   # XML-like content
    (b""),                   # Empty body
    ])
def test_large_request(app, payload):
    """Test large payloads request"""
        
    @app.aws.on_lambda_trigger()
    def test_handler():
        assert request.body == payload
        return True
    
    event = payload
    context = {}
    response = app.aws_lambda_handler(event, context)
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == True

@pytest.mark.parametrize(
    "payload", [
    #---------------------------------------------#
    (b"a" * 10000),          # Large payload
    (b"{'key': 'value'}"),   # XML-like content
    (b""),                   # Empty body
    ])
def test_large_response(app, payload):    
    """Test large payloads response"""
        
    @app.aws.on_lambda_trigger()
    def test_handler():
        return payload
   
    event = None
    context = {}
    response = app.aws_lambda_handler(event, context)
    assert response["statusCode"] == 200
    assert response["body"].encode() == payload

@pytest.mark.parametrize(
    "handler_exception", [
    #-------------------------------------#
    (ValueError("Test ValueError", True)), 
    (KeyError("Test KeyError", True)), 
    ])
def test_custom_exceptions(app, handler_exception):
    """Test custom exceptions"""
        
    @app.aws.on_lambda_trigger()
    def test_handler():
        raise handler_exception

    event = None
    context = {}
    with pytest.raises(Exception) as ex:
        response = app.aws_lambda_handler(event, context)
    assert ex.typename == "Exception"
    assert "Internal Server Error" in ex.value.args[0]
    
@pytest.mark.parametrize(
    "error_code", [
    #---------------------------------------------#
    (500), 
    (501), 
    (502),
    ])
def test_custom_error_codes(app, error_code):
    """Test custom error codes"""
        
    @app.aws.on_lambda_trigger()
    def test_handler():
        response = Response(content=f"{error_code} error")
        response.status_code = int(error_code)
        return response

    event = None
    context = {}
    with pytest.raises(Exception) as ex:
        response = app.aws_lambda_handler(event, context)
    assert ex.typename == "Exception"
    assert Response.description(error_code) in ex.value.args[0]