import pytest
from typing import List
from decimal import Decimal
from cloudx import request, Response
from cloudx.asgi.response import HTTP_STATUS_DESC
from tests.aws_events import load_event

@pytest.fixture
def dynamodb_stream_event():
    event = load_event("dynamodb_streams_record_event")
    event["Records"][0]["eventSource"] = "aws:dynamodb"
    return event

@pytest.mark.parametrize(
    "handler_response", [
    #----------------------------------------------------------------#
    ("simple string"),
    ({"key": "value", "nested": {"key2": "value2"}}), 
    ([1, 2, 3]), 
    (b"binary data" ), 
    (True), 
    (None),
    (5), 
    (1.2), 
    (Decimal("0.2")),
    ("None"),                                                         # without return 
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
def test_response_values(app, dynamodb_stream_event, handler_response):
    """Test different response values."""
            
    @app.aws.on_dynamoDB_stream(tables="test_table", events=["INSERT"])
    async def test_handler():
        if handler_response == "None":
            pass
        else:
            return handler_response
    
    context = {}
    table_name = "test_table"
    dynamodb_stream_event["Records"][0]["eventSourceARN"] = f"arn:aws:dynamodb:us-west-2:111122223333:table/{table_name}/stream/2015-05-11T21:21:33.291"
    dynamodb_stream_event["Records"][0]["eventName"] = "INSERT"
    response = app.aws_lambda_handler(dynamodb_stream_event, context)
    
    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "table_name,        operation,  captured_type",[
    #---------------------------------------------------#
    ("test_table",     "INSERT",    "NEW_IMAGE"),
    ("test_table",     "REMOVE",    "OLD_IMAGE"),
    ("test_table",     "MODIFY",    "NEW_AND_OLD_IMAGES"),
    ])
def test_request_values(app, dynamodb_stream_event, table_name, operation, captured_type):
    """Test different response values."""
            
    @app.aws.on_dynamoDB_stream(tables=table_name, events=[operation])
    async def test_handler():
        assert request.source == "aws:dynamodb"
        assert request.method == operation
        assert request.json == {
            "table": table_name,
            "method": operation,
            "id": "A unique identifier for this event.",
            "type": captured_type,
            "keys": {
                "PartitionKeyName": "The partition key value of the modified item.",
                "SortKeyName": "The sort key value of the modified item (if applicable)."
            },
            "old": {
                "AttributeName": "The previous value of the attribute before the event."
            },
            "new": {
                "AttributeName": "The new value of the attribute after the event."
            }
        }
        return True
    
    context = {}
    dynamodb_stream_event["Records"][0]["eventSourceARN"] = f"arn:aws:dynamodb:us-west-2:111122223333:table/{table_name}/stream/2015-05-11T21:21:33.291"
    dynamodb_stream_event["Records"][0]["eventName"] = operation
    dynamodb_stream_event["Records"][0]["dynamodb"]["StreamViewType"] = captured_type
    response = app.aws_lambda_handler(dynamodb_stream_event, context)
    
    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "table_name,              methods", [
    #----------------------------------------------------#
    ("test_table",        "INSERT"),
    ("test_table",        "REMOVE"), 
    ("test_table",        "MODIFY"), 
    ("test_table",        "NotDynamodbOp"), 
    ("test_table",        None),
    ("test_table",        ["INSERT"]),
    ("test_table",        ["REMOVE"]), 
    ("test_table",        ["MODIFY"]), 
    ("test_table",        []),
    ("test_table",        ["INSERT", "REMOVE"]),
    ("test_table",        ["INSERT", "MODIFY"]),
    ("test_table",        ["REMOVE", "MODIFY"]),
    ("test_table",        ["MODIFY", "REMOVE"]),
    ("test_table",        ["INSERT", "REMOVE", "MODIFY"]),
    ("test_table",        ["INSERT", "NotDynamodbOp"]),
    ("test_table",        ["INSERT", None]),
    ("test_table",        ["INSERT", []]),
    ("test_table",        ["INSERT", ["MODIFY"]]),
    ])
def test_dynamodb_methods(app, dynamodb_stream_event, table_name, methods):
    """All possible methods"""
        
    try:    
        if methods is None:
            @app.aws.on_dynamoDB_stream(tables=table_name)
            async def dynamodb_handler():
                assert request.method in ["INSERT", "REMOVE", "MODIFY"]
                return True
        else:
            @app.aws.on_dynamoDB_stream(tables=table_name, events=methods)
            async def dynamodb_handler():
                assert request.method in ["INSERT", "REMOVE", "MODIFY"]
                return True
    except Exception as e:
        if isinstance(methods, List) and any(item is None or not isinstance(item, str) for item in methods):
            assert "is not supported." in str(e)
            return  # Return early to mark this test as passed without executing further
        if isinstance(methods, str) or methods is None:  # If the method is a list (e.g., ["GET", "POST"])
            methods = [methods]
        else:
            methods = methods
        if any(item in methods for item in ["NotDynamodbOp"]): # Check if any method is invalid
            assert "is not supported." in str(e)
            return  # Return early to mark this test as passed without executing further
        else:
            raise e

    context = {}
    
    if isinstance(methods, str)or methods is None:  # If the method is a list (e.g., ["GET", "POST"])
        methods = [methods]
    elif methods == []:
        methods = ["INSERT"]
    else:
        methods = methods
    
    for m in methods:
        dynamodb_stream_event["Records"][0]["eventSourceARN"] = f"arn:aws:dynamodb:us-west-2:111122223333:table/{table_name}/stream/2015-05-11T21:21:33.291"
        dynamodb_stream_event["Records"][0]["eventName"] = m
        if m is not None and m != []:
            dynamodb_stream_event["Records"][0]["eventName"] = m
        else:
            dynamodb_stream_event["Records"][0]["eventName"] = "INSERT" # just to check any event
        
        response = app.aws_lambda_handler(dynamodb_stream_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}
        assert "batchItemFailures" not in response


@pytest.mark.parametrize(
    "table_names,                              operations,                             status_code",[
    #----------------------------------------------------------------------------------------------#
    (["test_table-1"],                      ["INSERT"],                 200), # one event all match
    (["test_table-1"],                      ["REMOVE"],                 200), # one event all match
    (["test_table-1"],                      ["MODIFY"],                 405), # one event path match method not match
    (["test_table-2"],                      ["INSERT"],                 404), # one event path not match method match
    (["test_table-2"],                      ["MODIFY"],                 404), # one event path not match method not match
    (["test_table-121"],                    ["INSERT"],                 200), # one event all match wildcard
    (["test_table-1", "test_table-1"],      ["INSERT", "REMOVE"],       200), # multi events all match
    (["test_table-1", "test_table-2"],      ["INSERT", "REMOVE"],       404), # multi events... one path not match
    (["test_table-1", "test_table-1"],      ["INSERT", "MODIFY"],       405), # multi events... one method not match
    (["test_table-2", "test_table-2"],      ["INSERT", "REMOVE"],       404), # multi events... all path not match
    (["test_table-1", "test_table-1"],      ["INSERT", "MODIFY"],       405), # multi events... all method not match
    (["test_table-12", "test_table-3"],     ["INSERT", "REMOVE"],       200), # multi events... all method not match
    ])
def test_dynamodb_stream_event(app, dynamodb_stream_event, table_names, operations, status_code):
    
    @app.aws.on_dynamoDB_stream(tables=["test_table-1*", "test_table-3"], events=["INSERT", "REMOVE"])
    async def dynamodb_handler():
        return True
    
    ref_record = dynamodb_stream_event["Records"][0].copy()
    dynamodb_stream_event["Records"] = []
    for table_name, operation in zip(table_names, operations):
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:dynamodb:us-west-2:111122223333:table/{table_name}/stream/2015-05-11T21:21:33.291"
        record["eventName"] = operation
        dynamodb_stream_event["Records"].append(record)
    
    if status_code != 200:
        with pytest.raises(Exception) as ex:
            response = app.aws_lambda_handler(dynamodb_stream_event, {})
        assert ex.typename == "Exception"
        assert HTTP_STATUS_DESC[status_code] in ex.value.args[0]
    else:
        response = app.aws_lambda_handler(dynamodb_stream_event, {})
        assert response["statusCode"] == 200
        assert response["body"] == {}

@pytest.mark.parametrize(
"table_name,          operation,                     event_ids",[
    #----------------------------------------------------------------------#
    ("test_bucket-1",     "INSERT",      ["OK", "OK", "OK"]),       # No Exception
    ("test_bucket-1",     "INSERT",      ["Fail", "OK", "OK"]),     # Exception in 1st evnt
    ("test_bucket-1",     "INSERT",      ["OK", "Fail", "OK"]),     # Exception in middle evnt
    ("test_bucket-1",     "INSERT",      ["OK", "OK", "Fail"]),     # Exception in last evnt
    ("test_bucket-1",     "INSERT",      ["Fail", "OK", "Fail"]),   # More then 1 exception
    ("test_bucket-1",     "INSERT",      ["Fail", "Fail", "Fail"]), # Exception in all events
    ])
def test_custom_exceptions(app, dynamodb_stream_event, table_name, operation, event_ids):
    
    @app.aws.on_dynamoDB_stream(tables="test_bucket-1", events=["INSERT"])
    async def dynamodb_handler():
        if request.json["id"] == "Fail":
            raise Exception("Record Failed")
        return True

    ref_record = dynamodb_stream_event["Records"][0].copy()
    dynamodb_stream_event["Records"] = []
    for event_id in event_ids:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:dynamodb:us-west-2:111122223333:table/{table_name}/stream/2015-05-11T21:21:33.291"
        record["eventName"] = operation
        record["eventID"] = event_id
        dynamodb_stream_event["Records"].append(record)
    
    if "Fail" not in event_ids:
        response = app.aws_lambda_handler(dynamodb_stream_event, {})
        assert response["statusCode"] == 200
        assert response["body"] == {}
    else:
        with pytest.raises(Exception) as ex:
            response = app.aws_lambda_handler(dynamodb_stream_event, {})
        assert ex.typename == "Exception"
        assert "Internal Server Error" in ex.value.args[0]

@pytest.mark.parametrize(
"table_name,          operation,                     event_ids",[
    #----------------------------------------------------------------------#
    ("test_bucket-1",     "INSERT",      ["OK", "OK", "OK"]),       # No Exception
    ("test_bucket-1",     "INSERT",      ["Fail", "OK", "OK"]),     # Exception in 1st evnt
    ("test_bucket-1",     "INSERT",      ["OK", "Fail", "OK"]),     # Exception in middle evnt
    ("test_bucket-1",     "INSERT",      ["OK", "OK", "Fail"]),     # Exception in last evnt
    ("test_bucket-1",     "INSERT",      ["Fail", "OK", "Fail"]),   # More then 1 exception
    ("test_bucket-1",     "INSERT",      ["Fail", "Fail", "Fail"]), # Exception in all events
    ])
def test_custom_errors(app, dynamodb_stream_event, table_name, operation, event_ids):
    
    @app.aws.on_dynamoDB_stream(tables="test_bucket-1", events=["INSERT"])
    async def dynamodb_handler():
        if request.json["id"] == "Fail":
            return Response(content="Record Failed", status_code=500)
        return True

    ref_record = dynamodb_stream_event["Records"][0].copy()
    dynamodb_stream_event["Records"] = []
    for event_id in event_ids:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:dynamodb:us-west-2:111122223333:table/{table_name}/stream/2015-05-11T21:21:33.291"
        record["eventName"] = operation
        record["eventID"] = event_id
        dynamodb_stream_event["Records"].append(record)
    
    if "Fail" not in event_ids:
        response = app.aws_lambda_handler(dynamodb_stream_event, {})
        assert response["statusCode"] == 200
        assert response["body"] == {}
    else:
        with pytest.raises(Exception) as ex:
            response = app.aws_lambda_handler(dynamodb_stream_event, {})
        assert ex.typename == "Exception"
        assert "Internal Server Error" in ex.value.args[0]
