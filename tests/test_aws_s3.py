import pytest
from typing import List
from decimal import Decimal
from cloudx import request, Response
from cloudx.asgi.response import HTTP_STATUS_DESC
from tests.aws_events import load_event

@pytest.fixture
def s3_event():
    event = load_event("s3_notification_event")
    event["Records"][0]["eventSource"] = "aws:s3"
    event["Records"][0]["eventTime"] = "2019-09-03T19:37:27.192Z"
    event["Records"][0]["s3"]["object"]["eTag"] = "b21b84d653bb07b05b1e6b33684dc11b"
    event["Records"][0]["s3"]["object"]["sequencer"] = "0C0F6F405D6ED209E1"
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
def test_response_values(app, s3_event, handler_response):
    """Test different response values."""
            
    @app.aws.on_s3(buckets="test_bucket")
    async def test_handler():
        if handler_response == "None":
            pass
        else:
            return handler_response
    
    context = {}
    s3_event["Records"][0]["s3"]["bucket"]["name"] = "test_bucket" 
    s3_event["Records"][0]["eventName"] = "ReducedRedundancyLostObject" # just to check any event
    response = app.aws_lambda_handler(s3_event, context)

    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "bucket_name,        object_name,       operation,          action,                        size",[
    #-----------------------------------------------------------------------------------------------#
    ("test_bucket",     "object-id-1",     "ObjectCreated",     "Put",                          5),
    ("test_bucket",     "object-id-1",     "ObjectCreated",     "Copy",                         10),
    ("test_bucket",     "object-id-1",     "ObjectCreated",     "Post",                         100),
    ("test_bucket",     "object-id-1",     "ObjectCreated",     "CompleteMultipartUpload",      1209090909),
    ("test_bucket",     "object-id-1",     "ObjectCreated",     "InitiateMultipartUpload",      222),
    ("test_bucket_1",   "object-id-2",     "ObjectRemoved",     "Delete",                       63726472648723),
    ("test_bucket_1",   "object-id-2",     "ObjectRemoved",     "DeleteMarkerCreated",          0),    
    ("test_bucket_1",   "object-id-2",     "ObjectRestore",     "Post",                         10),
    ("test_bucket_1",   "object-id-2",     "ObjectRestore",     "ObjectRestore",                10),
    ])
def test_request_values(app, s3_event, bucket_name, object_name, operation, action, size):
    """Test different response values."""
            
    @app.aws.on_s3(buckets=bucket_name)
    async def test_handler():
        assert request.method == operation
        assert request.source == "aws:s3"
        assert request.path_params == {}
        assert request.query_params == {}
        assert request.json == {"time": "2019-09-03T19:37:27.192Z", 
                                "bucket": bucket_name, 
                                "type": operation, 
                                "action": action, 
                                "key": object_name, 
                                "size": size, 
                                "eTag": "b21b84d653bb07b05b1e6b33684dc11b", 
                                "sequencer": "0C0F6F405D6ED209E1"}
        return True
    
    context = {}
    s3_event["Records"][0]["s3"]["bucket"]["name"] = bucket_name
    s3_event["Records"][0]["s3"]["object"]["key"] = object_name
    s3_event["Records"][0]["s3"]["object"]["size"] = size
    s3_event["Records"][0]["eventName"] = f"{operation}:{action}"
    response = app.aws_lambda_handler(s3_event, context)

    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "bucket_name,              methods", [
    #----------------------------------------------------#
    ("test_bucket",        "ObjectCreated"),
    ("test_bucket",        "ObjectRemoved"), 
    ("test_bucket",        "ObjectRestore"), 
    ("test_bucket",        "ReducedRedundancyLostObject"), 
    ("test_bucket",        "Replication"), 
    ("test_bucket",        "LifecycleTransition"), 
    ("test_bucket",        "IntelligentTiering"), 
    ("test_bucket",        "ObjectTagging"), 
    ("test_bucket",        "ObjectAcl"),
    ("test_bucket",        "NotS3Op"),
    ("test_bucket",        None),
    ("test_bucket",        ["ObjectCreated", "Replication"]),
    ("test_bucket",        ["ObjectCreated", "NotS3Op"]),
    ("test_bucket",        ["ObjectCreated", None]),
    ("test_bucket",        []),
    ("test_bucket",        ["ObjectCreated", []]),
    ("test_bucket",        ["ObjectCreated", ["ObjectCreated"]]),
    ("test_bucket",        ["ObjectCreated", [None]]),
    ])
def test_s3_methods(app, s3_event, bucket_name, methods):
    """All possible methods"""
        
    try:    
        if methods is None:
            @app.aws.on_s3(buckets=bucket_name)
            async def s3_handler():
                assert request.method in ["ObjectCreated", "ObjectRemoved", "ObjectRestore", "ReducedRedundancyLostObject", "Replication",
                        "LifecycleExpiration", "LifecycleTransition", "IntelligentTiering", "ObjectTagging", "ObjectAcl"]
                return True
        else:
            @app.aws.on_s3(buckets=bucket_name, events=methods)
            async def s3_handler():
                assert request.method in ["ObjectCreated", "ObjectRemoved", "ObjectRestore", "ReducedRedundancyLostObject", "Replication",
                        "LifecycleExpiration", "LifecycleTransition", "IntelligentTiering", "ObjectTagging", "ObjectAcl"]
                return True
    except Exception as e:
        if isinstance(methods, List) and any(item is None or not isinstance(item, str) for item in methods):
            assert "is not supported." in str(e)
            return  # Return early to mark this test as passed without executing further
        if isinstance(methods, str) or methods is None:  # If the method is a list (e.g., ["GET", "POST"])
            methods = [methods]
        else:
            methods = methods
        if any(item in methods for item in ["NotS3Op"]): # Check if any method is invalid
            assert "is not supported." in str(e)
            return  # Return early to mark this test as passed without executing further
        else:
            raise e

    context = {}
    
    if isinstance(methods, str)or methods is None:  # If the method is a list (e.g., ["GET", "POST"])
        methods = [methods]
    elif methods == []:
        methods = ["ReducedRedundancyLostObject"]
    else:
        methods = methods
    
    for m in methods:
        s3_event["Records"][0]["s3"]["bucket"]["name"] = bucket_name 
        if m is not None and m != []:
            s3_event["Records"][0]["eventName"] = m
        else:
            s3_event["Records"][0]["eventName"] = "ReducedRedundancyLostObject" # just to check any event
        
        response = app.aws_lambda_handler(s3_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}
        assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "bucket_names,                              operations,                             actions,                status_code",[
    #-------------------------------------------------------------------------------------------------------------------#
    (["test_bucket-1"],                     ["ObjectCreated"],                      ["Put"],                        200), # one event all match
    (["test_bucket-1"],                     ["ObjectCreated"],                      ["CompleteMultipartUpload"],    200), # one event all match
    (["test_bucket-1"],                     ["ObjectRemoved"],                      ["xxxxxxxx"],                   200), # one event all match
    (["test_bucket-1"],                     ["ObjectRestore"],                      ["Delete"],                     405), # one event path match method not match
    (["test_bucket-2"],                     ["ObjectCreated"],                      ["Post"],                       404), # one event path not match method match
    (["test_bucket-2"],                     ["ObjectRestore"],                      ["Post"],                       404), # one event path not match method not match
    (["test_bucket-121"],                   ["ObjectCreated"],                      ["Put"],                        200), # one event all match wildcard
    (["test_bucket-1", "test_bucket-1"],    ["ObjectCreated", "ObjectRemoved"],     ["Put", "Post"],                200), # multi events all match
    (["test_bucket-1", "test_bucket-2"],    ["ObjectCreated", "ObjectRemoved"],     ["Put", "Post"],                404), # multi events... one path not match
    (["test_bucket-1", "test_bucket-1"],    ["ObjectCreated", "ObjectRestore"],     ["Put", "Post"],                405), # multi events... one method not match
    (["test_bucket-2", "test_bucket-2"],    ["ObjectCreated", "ObjectRemoved"],     ["Put", "Post"],                404), # multi events... all path not match
    (["test_bucket-1", "test_bucket-1"],    ["ObjectRestore", "ObjectRestore"],     ["Put", "Post"],                405), # multi events... all method not match
    (["test_bucket-121", "test_bucket-3"],  ["ObjectCreated", "ObjectRemoved"],     ["Put", "Post"],                200), # multi events all match
    ])
def test_s3_event(app, s3_event, bucket_names, operations, actions, status_code):
    
    @app.aws.on_s3(buckets=["test_bucket-1*", "test_bucket-3"], events=["ObjectCreated", "ObjectRemoved"])
    async def s3_handler():
        return True
    
    ref_record = s3_event["Records"][0].copy()
    s3_event["Records"] = []
    for bucket_name, operation, action in zip(bucket_names, operations, actions):
        record = ref_record.copy()
        record["s3"]["bucket"]["name"] = bucket_name
        record["eventName"] = f"{operation}:{action}"
        s3_event["Records"].append(record)
    
    if status_code != 200:
        with pytest.raises(Exception) as ex:
            response = app.aws_lambda_handler(s3_event, {})
        assert ex.typename == "Exception"
        assert HTTP_STATUS_DESC[status_code] in ex.value.args[0]
    else:
        response = app.aws_lambda_handler(s3_event, {})
        assert response["statusCode"] == 200
        assert response["body"] == {}
        
@pytest.mark.parametrize(
    "bucket_name,          operation,                     actions",[
    #----------------------------------------------------------------------#
    ("test_bucket-1",     "ObjectCreated",      ["Put", "Copy", "Put"]),    # No Exception
    ("test_bucket-1",     "ObjectCreated",      ["Fail", "Copy", "Put"]),   # Exception in 1st evnt
    ("test_bucket-1",     "ObjectCreated",      ["Post", "Fail", "Copy"]),  # Exception in middle evnt
    ("test_bucket-1",     "ObjectCreated",      ["Put", "Post", "Fail"]),   # Exception in last evnt
    ("test_bucket-1",     "ObjectCreated",      ["Fail", "Post", "Fail"]),  # More then 1 exception
    ("test_bucket-1",     "ObjectCreated",      ["Fail", "Fail", "Fail"]),  # Exception in all events
    ])
def test_custom_exceptions(app, s3_event, bucket_name, operation, actions):
    
    @app.aws.on_s3(buckets="test_bucket-1", events=["ObjectCreated"])
    async def s3_handler():
        if request.json["action"] == "Fail":
            raise Exception("Record Failed")
        return True

    ref_record = s3_event["Records"][0].copy()
    s3_event["Records"] = []
    for action in actions:
        record = ref_record.copy()
        record["s3"]["bucket"]["name"] = bucket_name
        record["eventName"] = f"{operation}:{action}"
        s3_event["Records"].append(record)
    
    if "Fail" not in actions:
        response = app.aws_lambda_handler(s3_event, {})
        assert response["statusCode"] == 200
        assert response["body"] == {}
    else:
        with pytest.raises(Exception) as ex:
            response = app.aws_lambda_handler(s3_event, {})
        assert ex.typename == "Exception"
        assert "Internal Server Error" in ex.value.args[0]

@pytest.mark.parametrize(
    "bucket_name,          operation,                     actions",[
    #----------------------------------------------------------------------#
    ("test_bucket-1",     "ObjectCreated",      ["Put", "Copy", "Put"]),    # No Exception
    ("test_bucket-1",     "ObjectCreated",      ["Fail", "Copy", "Put"]),   # Exception in 1st evnt
    ("test_bucket-1",     "ObjectCreated",      ["Post", "Fail", "Copy"]),  # Exception in middle evnt
    ("test_bucket-1",     "ObjectCreated",      ["Put", "Post", "Fail"]),   # Exception in last evnt
    ("test_bucket-1",     "ObjectCreated",      ["Fail", "Post", "Fail"]),  # More then 1 exception
    ("test_bucket-1",     "ObjectCreated",      ["Fail", "Fail", "Fail"]),  # Exception in all events
    ])
def test_custom_errors(app, s3_event, bucket_name, operation, actions):
    
    @app.aws.on_s3(buckets="test_bucket-1", events=["ObjectCreated"])
    async def s3_handler():
        if request.json["action"] == "Fail":
            return Response(content="Record Failed", status_code=500)
        return True

    ref_record = s3_event["Records"][0].copy()
    s3_event["Records"] = []
    for action in actions:
        record = ref_record.copy()
        record["s3"]["bucket"]["name"] = bucket_name
        record["eventName"] = f"{operation}:{action}"
        s3_event["Records"].append(record)
    
    if "Fail" not in actions:
        response = app.aws_lambda_handler(s3_event, {})
        assert response["statusCode"] == 200
        assert response["body"] == {}
    else:
        with pytest.raises(Exception) as ex:
            response = app.aws_lambda_handler(s3_event, {})
        assert ex.typename == "Exception"
        assert "Internal Server Error" in ex.value.args[0]
