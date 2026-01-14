
import json
import pytest
import gzip
from decimal import Decimal
from cloudx import request, Response
from tests.aws_events import load_event

@pytest.fixture
def eb_event():
    return load_event("eventbridge_event")
    
@pytest.mark.parametrize(
    "event_type,                                        event_source,       body", [
    #----------------------------------------------------------------------------#
    ("Scheduled Event",                                 "aws.events",      None),
    ("Scheduled Event",                                 "aws.events",      "simple string"), 
    ("EC2 Instance State-change Notification",          "aws.ec2",         None), 
    ])
def test_event_bridge_types(app, eb_event, event_type, event_source, body):
    """eventBridge Types"""
    
    @app.aws.on_scheduler()
    async def test_handler():
        assert event_type == "Scheduled Event"
        assert request.source == "aws:scheduled_event"
        return True
            
    context = {}
    eb_event["detail-type"] = event_type
    eb_event["source"] = event_source
    if body is not None:
       eb_event = body 
    
    if event_type == "Scheduled Event":
        response = app.aws_lambda_handler(eb_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}
        assert "batchItemFailures" not in response
    else:
        with pytest.raises(Exception) as ex:
            response = app.aws_lambda_handler(eb_event, context)
        assert ex.typename == "Exception"
        assert "Unknown Event Type" in ex.value.args[0]

@pytest.mark.parametrize(
    "event_type,                    body", [
    #---------------------------------------------------------------------#
    ("Scheduled Event",        None),
    ("Scheduled Event",        "simple string"), 
    ("Scheduled Event",        {"key": "value", "nested": {"key2": "value2"}}), 
    ("Scheduled Event",        [1, 2, 3]),
    ("Scheduled Event",        b"binary data"), 
    ("Scheduled Event",        True), 
    ("Scheduled Event",        5), 
    ("Scheduled Event",        1.2),
    ])
def test_request_values(app, eb_event, event_type, body):
    """Test different request values."""
    
    @app.aws.on_scheduler()
    async def test_handler():
        if isinstance(body, (dict, list)):
            assert request.json == body
        elif isinstance(body, bytes):
            assert request.body == body
        elif body is None: 
            assert request.json == {"JSON object": "A JSON object that contains information specific to the event"}
        else:
            assert request.text == str(body)
        
        assert request.source == "aws:scheduled_event"
        return True
            
    context = {}
    eb_event["detail-type"] = event_type
    eb_event["source"] = "aws.ec2"
    if body is not None:
       eb_event = body 
    
    response = app.aws_lambda_handler(eb_event, context)
    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "handler_response,                                                      body", [
    #----------------------------------------------------------------------------------------#
    ("simple string",                                                  "simple string"),
    ({"key": "value", "nested": {"key2": "value2"}},                   "simple string"), 
    ([1, 2, 3],                                                        "simple string"), 
    (b"binary data",                                                   "simple string"), 
    (True,                                                             "simple string"), 
    (None,                                                             "simple string"),
    (5,                                                                "simple string"), 
    (1.2,                                                              "simple string"), 
    (Decimal("0.2"),                                                   "simple string"),
    (Response(content="simple string"),                                "simple string"), 
    (Response(content={"key": "value", "nested": {"key2": "value2"}}), "simple string"),
    (Response(content=[1, 2, 3]),                                      "simple string"), 
    (Response(content=b"binary data"),                                 "simple string"), 
    (Response(content=True),                                           "simple string"), 
    (Response(content=None),                                           "simple string"), 
    (Response(content=5),                                              "simple string"),
    (Response(content=1.2),                                            "simple string"), 
    (Response(Decimal("0.2")),                                         "simple string"),
    ("simple string",                                                  None),
    ({"key": "value", "nested": {"key2": "value2"}},                   None), 
    ([1, 2, 3],                                                        None), 
    (b"binary data",                                                   None), 
    (True,                                                             None), 
    (None,                                                             None),
    (5,                                                                None), 
    (1.2,                                                              None), 
    (Decimal("0.2"),                                                   None),
    (Response(content=None),                                           None), 
    (Response(content={"key": "value", "nested": {"key2": "value2"}}), None),
    (Response(content=[1, 2, 3]),                                      None), 
    (Response(content=b"binary data"),                                 None), 
    (Response(content=True),                                           None), 
    (Response(content=None),                                           None), 
    (Response(content=5),                                              None),
    (Response(content=1.2),                                            None), 
    (Response(Decimal("0.2")),                                         None),
    ])
def test_response_values(app, eb_event, handler_response, body):
    """Test different response values."""
    
    @app.aws.on_scheduler()
    async def test_handler():
        return handler_response
    
    context = {}
    eb_event["detail-type"] = "Scheduled Event"
    eb_event["source"] = "aws.ec2"
    if body is not None:
       eb_event = body 
    
    response = app.aws_lambda_handler(eb_event, context)
    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "body", [
    #----------------------#
    (b"a" * 10000),          # Large payload
    (b"{'key': 'value'}"),   # XML-like content
    (b""),                   # Empty body
    ])
def test_large_request(app, eb_event, body):
    """Test large payloads request"""
    
    @app.aws.on_scheduler()
    async def eb_handler():
        assert request.body == body
        return True
    
    context = {}
    eb_event["detail-type"] = "Scheduled Event"
    eb_event["source"] = "aws.ec2"
    if body is not None:
       eb_event = body 
    
    response = app.aws_lambda_handler(eb_event, context)
    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "payload", [
    #----------------------#
    (b"a" * 10000),          # Large payload
    (b"{'key': 'value'}"),   # XML-like content
    (b""),                   # Empty body
    ])
def test_large_response(app, eb_event, payload):    
    """Test large payloads response"""
    
    @app.aws.on_scheduler()
    async def eb_handler():
        return payload
    
    context = {}
    eb_event["detail-type"] = "Scheduled Event"
    eb_event["source"] = "aws.ec2"
    
    response = app.aws_lambda_handler(eb_event, context)
    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "payload", [
    #----------------------#
    ("simple string"),      
    (json.dumps({"key": "value", "nested": {"key2": "value2"}})),
    ])
def test_compressed_request(app, payload):
    """Test large payloads request"""
    
    @app.aws.on_scheduler()
    async def eb_handler():
        decompressed_data = gzip.decompress(request.body).decode("utf-8")
        assert decompressed_data == payload
        return True
    
    context = {}
    eb_event = gzip.compress(payload.encode("utf-8"))
    
    response = app.aws_lambda_handler(eb_event, context)
    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "body", [
    #----------------#
    (None),
    ("simple string"), 
    ])
def test_custom_exceptions(app, eb_event, body):
    """eventBridge Types"""
    
    @app.aws.on_scheduler()
    async def test_handler():
        raise Exception("handler exception")
            
    context = {}
    eb_event["detail-type"] = "Scheduled Event"
    eb_event["source"] = "aws.ec2"
    if body is not None:
       eb_event = body 
    
    with pytest.raises(Exception) as ex:
        response = app.aws_lambda_handler(eb_event, context)
    assert ex.typename == "Exception"
    assert "Internal Server Error" in ex.value.args[0]

@pytest.mark.parametrize(
    "body", [
    #----------------#
    (None),
    ("simple string"), 
    ])
def test_custom_errors(app, eb_event, body):
    """eventBridge Types"""
    
    @app.aws.on_scheduler()
    async def test_handler():
        return Response(content="handler exception", status_code=500)
            
    context = {}
    eb_event["detail-type"] = "Scheduled Event"
    eb_event["source"] = "aws.ec2"
    if body is not None:
       eb_event = body 
    
    with pytest.raises(Exception) as ex:
        response = app.aws_lambda_handler(eb_event, context)
    assert ex.typename == "Exception"
    assert "Internal Server Error" in ex.value.args[0]
