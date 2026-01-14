import json
import pytest
import base64
import gzip
import time
import asyncio
from datetime import datetime
from typing import List
from decimal import Decimal
from cloudx import request, Response
from cloudx.utils import asyncify
from cloudx.asgi.response import HTTP_STATUS_DESC
from tests.aws_events import load_event

@pytest.fixture
def sqs_event():
    event = load_event("sqs_standard_queue_message_event")
    event["Records"][0]["eventSource"] = "aws:sqs"
    return event

@pytest.mark.parametrize(
    "handler_response,                                          enable_partial_batch", [
    #-------------------------------------------------------------------------#
    ("simple string",                                                                                       False),
    ({"key": "value", "nested": {"key2": "value2"}},                                                        False), 
    ([1, 2, 3],                                                                                             False), 
    (b"binary data",                                                                                        False), 
    (True,                                                                                                  False), 
    (None,                                                                                                  False),
    (5,                                                                                                     False), 
    (1.2,                                                                                                   False), 
    (Decimal("0.2"),                                                                                        False),
    ("None",                                                                                                False), # without return
    (b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00",  False), 
    (Response(content="simple string"),                                                                     False), 
    (Response(content={"key": "value", "nested": {"key2": "value2"}}),                                      False),
    (Response(content=[1, 2, 3]),                                                                           False), 
    (Response(content=b"binary data"),                                                                      False), 
    (Response(content=True),                                                                                False), 
    (Response(content=None),                                                                                False), 
    (Response(content=5),                                                                                   False), 
    (Response(content=1.2),                                                                                 False), 
    (Response(Decimal("0.2")),                                                                              False),
    ("simple string",                                                                                       True),
    ({"key": "value", "nested": {"key2": "value2"}},                                                        True), 
    ([1, 2, 3],                                                                                             True), 
    (b"binary data",                                                                                        True), 
    (True,                                                                                                  True), 
    (None,                                                                                                  True),
    (5,                                                                                                     True), 
    (1.2,                                                                                                   True), 
    (Decimal("0.2"),                                                                                        True),
    ("None",                                                                                                True),  # without return 
    (b"\x1f\x8b\x08\x00\xedj\x82g\x02\xff+\xce\xcc-\xc8IU(.)\xca\xccK\x07\x00\x0f\xa8%\x12\r\x00\x00\x00",  True), 
    (Response(content="simple string"),                                                                     True), 
    (Response(content={"key": "value", "nested": {"key2": "value2"}}),                                      True),
    (Response(content=[1, 2, 3]),                                                                           True), 
    (Response(content=b"binary data"),                                                                      True), 
    (Response(content=True),                                                                                True), 
    (Response(content=None),                                                                                True), 
    (Response(content=5),                                                                                   True), 
    (Response(content=1.2),                                                                                 True), 
    (Response(Decimal("0.2")),                                                                              True),
    ])
def test_response_values(app, sqs_event, handler_response, enable_partial_batch):
    """Test different response values."""
            
    @app.aws.on_sqs(names="test_sqs", batch=enable_partial_batch)
    async def test_handler():
        if handler_response == "None":
            pass
        else:
            return handler_response
    
    context = {}
    queue_name = "test_sqs"
    sqs_event["Records"][0]["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}" 
    response = app.aws_lambda_handler(sqs_event, context)

    assert response["statusCode"] == 200
    assert response["body"] == {}
    if enable_partial_batch:
        response["batchItemFailures"] = []
    else:
        assert "batchItemFailures" not in response
    
@pytest.mark.parametrize(
    "body", [
    #-----------------------------------------------#
    ("simple string"), 
    ({"key": "value", "nested": {"key2": "value2"}}), 
    ([1, 2, 3]),
    #(b"binary data"), 
    (True), 
    (None), 
    (5), 
    (1.2),
    (Decimal("0.2")),
    ])
def test_request_values(app, sqs_event, body):
    """Test different response values."""
            
    @app.aws.on_sqs(names="test_sqs")
    async def test_handler():
        assert request.source == "aws:sqs"
        if isinstance(body, (dict, list)):
            assert request.json == body
        elif isinstance(body, bytes):
            assert request.json == base64.b64encode(body).decode("utf-8")
        elif body is None: 
            assert request.body == b""
        else:
            assert request.text == str(body)
        return True
    
    class CustomEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, Decimal):
                return float(obj)  # Convert Decimal to float
            elif isinstance(obj, bytes):
                return base64.b64encode(obj).decode("utf-8")  # Convert binary to Base64 string
            return super().default(obj)

    context = {}
    queue_name = "test_sqs"
    sqs_event["Records"][0]["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
    sqs_event["Records"][0]["body"] = None if body is None else json.dumps(body, cls=CustomEncoder, indent=4) 
    response = app.aws_lambda_handler(sqs_event, context)

    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "payload,                 expected_result", [
    #---------------------------------------#
    ("a" * 10000,               "a" * 10000),          # Large payload
    ("",                         None),                # Empty body
    ])
def test_large_request(app, sqs_event, payload, expected_result):
    """Test large payloads request"""
        
    @app.aws.on_sqs(names="test_sqs")
    def test_handler():
        assert request.text == expected_result
        return True
    
    context = {}
    queue_name = "test_sqs"
    sqs_event["Records"][0]["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
    sqs_event["Records"][0]["body"] = str(payload)
    response = app.aws_lambda_handler(sqs_event, context)

    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "payload", [
    #---------------------------------------#
    ("simple string"),          
    (json.dumps({"key": "value", "nested": {"key2": "value2"}}))
    ])
def test_compressed_request(app, sqs_event, payload):
    """Test large payloads request"""
        
    @app.aws.on_sqs(names="test_sqs")
    def test_handler():
        decompressed_data = gzip.decompress(request.body).decode("utf-8")
        assert decompressed_data == payload
        return True
    
    context = {}
    compressed_data = gzip.compress(payload.encode("utf-8"))    
    queue_name = "test_sqs"
    sqs_event["Records"][0]["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
    sqs_event["Records"][0]["body"] = compressed_data
    response = app.aws_lambda_handler(sqs_event, context)

    assert response["statusCode"] == 200
    assert response["body"] == {}
    assert "batchItemFailures" not in response

@pytest.mark.parametrize(
    "queue_names,                 partial_count,   is_partial,  status_code",[
    #-----------------------------------------------------------------------#
    (["test_sqs-1"],                    0,          False,          200), # one event all match
    (["test_sqs-2"],                    0,          False,          404), # one event path not match 
    (["test_sqs-1211"],                 0,          False,          200), # one event all match wildcard
    (["test_sqs-1", "test_sqs-1"],      0,          False,          200), # multi events all match
    (["test_sqs-1", "test_sqs-2"],      0,          False,          404), # multi events... one path not match
    (["test_sqs-2", "test_sqs-2"],      0,          False,          404),# multi events... all path not match
    (["test_sqs-1"],                    0,          True,           200), # one event all match
    (["test_sqs-2"],                    1,          True,           200), # one event path not match
    (["test_sqs-1211"],                 0,          True,           200), # one event all match wildcard
    (["test_sqs-1", "test_sqs-1"],      0,          True,           200), # multi events all match
    (["test_sqs-1", "test_sqs-2"],      1,          True,           200), # multi events... one path not match
    (["test_sqs-2", "test_sqs-2"],      2,          True,           200),# multi events... all path not match
    (["test_sqs-1211", "test_sqs-3"],   0,          True,           200),# multi events... all path are match
    ])
def test_sqs_event(app, sqs_event, queue_names, partial_count, is_partial, status_code):
    
    @app.aws.on_sqs(names=["test_sqs-1*", "test_sqs-3"], batch=is_partial)
    async def s3_handler():
        return True
    
    ref_record = sqs_event["Records"][0].copy()
    sqs_event["Records"] = []
    context = {}
    for queue_name in queue_names:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
        record["body"] = str("body")
        sqs_event["Records"].append(record)
    
    if is_partial == False:
        if status_code != 200:
            with pytest.raises(Exception) as ex:
                response = app.aws_lambda_handler(sqs_event, context)
            assert ex.typename == "Exception"
            assert HTTP_STATUS_DESC[status_code] in ex.value.args[0]
        else:
            response = app.aws_lambda_handler(sqs_event, context)
            assert response["statusCode"] == 200
            assert response["body"] == {}
    else:
        response = app.aws_lambda_handler(sqs_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}    
        len(response["batchItemFailures"]) == partial_count

@pytest.mark.parametrize(
    "bodies,                     is_partial,  partial_count, status_code",[
    #-------------------------------------------------------------------------------#
    (["OK"],                       False,          0,         200), # one event all match
    (["OK"],                       True,           0,         200), # one event all match

    (["Fail"],                     False,          0,         500), # one event path not match method match
    (["Fail"],                     True,           1,         200), # one event path not match method match
    
    (["OK", "OK"],                 False,          0,         200), # one event path not match method match
    (["OK", "OK"],                 True,           0,         200), # one event path not match method match
    
    (["OK", "Fail"],               False,          0,         500), # one event path not match method match
    (["OK", "Fail"],               True,           1,         200), # one event path not match method match
    
    (["Fail", "OK"],               False,          0,         500), # one event path not match method match
    (["Fail", "OK"],               True,           1,         200), # one event path not match method match

    (["Fail", "Fail"],             False,          0,         500), # one event path not match method match
    (["Fail", "Fail"],             True,           2,         200), # one event path not match method match

    (["OK", "OK", "OK"],           False,          0,         200), # one event path not match method match
    (["OK", "OK", "OK"],           True,           0,         200), # one event path not match method match

    (["Fail", "OK", "OK"],         False,          0,         500), # one event path not match method match
    (["Fail", "OK", "OK"],         True,           1,         200), # one event path not match method match

    (["OK", "Fail", "OK"],         False,          0,         500), # one event path not match method match
    (["OK", "Fail", "OK"],         True,           1,         200), # one event path not match method match

    (["OK", "OK", "Fail"],         False,          0,         500), # one event path not match method match
    (["OK", "OK", "Fail"],         True,           1,         200), # one event path not match method match

    (["Fail", "OK", "Fail"],       False,          0,         500), # one event path not match method match
    (["Fail", "OK", "Fail"],       True,           2,         200), # one event path not match method match

    (["Fail", "Fail", "Fail"],     False,          0,         500), # one event path not match method match
    (["Fail", "Fail", "Fail"],     True,           3,         200), # one event path not match method match
])
def test_custom_exceptions(app, sqs_event, bodies, partial_count, is_partial, status_code):
    
    @app.aws.on_sqs(names="test_sqs", batch=is_partial)
    async def s3_handler():
        if request.text == "Fail":
            raise Exception("Record Failed")
        return True
        
    ref_record = sqs_event["Records"][0].copy()
    sqs_event["Records"] = []
    context = {}
    queue_name = "test_sqs"
    for body in bodies:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
        record["body"] = body
        sqs_event["Records"].append(record)
    
    if is_partial == False:
        if status_code != 200:
            with pytest.raises(Exception) as ex:
                response = app.aws_lambda_handler(sqs_event, context)
            assert ex.typename == "Exception"
            assert "Internal Server Error" in ex.value.args[0]
        else:
            response = app.aws_lambda_handler(sqs_event, context)
            assert response["statusCode"] == 200
            assert response["body"] == {}
    else:
        response = app.aws_lambda_handler(sqs_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}    
        len(response["batchItemFailures"]) == partial_count

@pytest.mark.parametrize(
    "bodies,                     is_partial,  partial_count, status_code",[
    #-------------------------------------------------------------------------------#
    (["OK"],                       False,          0,         200), # one event all match
    (["OK"],                       True,           0,         200), # one event all match

    (["Fail"],                     False,          0,         500), # one event path not match method match
    (["Fail"],                     True,           1,         200), # one event path not match method match
    
    (["OK", "OK"],                 False,          0,         200), # one event path not match method match
    (["OK", "OK"],                 True,           0,         200), # one event path not match method match
    
    (["OK", "Fail"],               False,          0,         500), # one event path not match method match
    (["OK", "Fail"],               True,           1,         200), # one event path not match method match
    
    (["Fail", "OK"],               False,          0,         500), # one event path not match method match
    (["Fail", "OK"],               True,           1,         200), # one event path not match method match

    (["Fail", "Fail"],             False,          0,         500), # one event path not match method match
    (["Fail", "Fail"],             True,           2,         200), # one event path not match method match

    (["OK", "OK", "OK"],           False,          0,         200), # one event path not match method match
    (["OK", "OK", "OK"],           True,           0,         200), # one event path not match method match

    (["Fail", "OK", "OK"],         False,          0,         500), # one event path not match method match
    (["Fail", "OK", "OK"],         True,           1,         200), # one event path not match method match

    (["OK", "Fail", "OK"],         False,          0,         500), # one event path not match method match
    (["OK", "Fail", "OK"],         True,           1,         200), # one event path not match method match

    (["OK", "OK", "Fail"],         False,          0,         500), # one event path not match method match
    (["OK", "OK", "Fail"],         True,           1,         200), # one event path not match method match

    (["Fail", "OK", "Fail"],       False,          0,         500), # one event path not match method match
    (["Fail", "OK", "Fail"],       True,           2,         200), # one event path not match method match

    (["Fail", "Fail", "Fail"],     False,          0,         500), # one event path not match method match
    (["Fail", "Fail", "Fail"],     True,           3,         200), # one event path not match method match
])
def test_custom_errors(app, sqs_event, bodies, partial_count, is_partial, status_code):
    
    @app.aws.on_sqs(names="test_sqs", batch=is_partial)
    async def s3_handler():
        if request.text == "Fail":
            return Response(content="Record Failed", status_code=500)
        return True
        
    ref_record = sqs_event["Records"][0].copy()
    sqs_event["Records"] = []
    context = {}
    queue_name = "test_sqs"
    for body in bodies:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
        record["body"] = body
        sqs_event["Records"].append(record)
    
    if is_partial == False:
        if status_code != 200:
            with pytest.raises(Exception) as ex:
                response = app.aws_lambda_handler(sqs_event, context)
            assert ex.typename == "Exception"
            assert "Internal Server Error" in ex.value.args[0]
        else:
            response = app.aws_lambda_handler(sqs_event, context)
            assert response["statusCode"] == 200
            assert response["body"] == {}
    else:
        response = app.aws_lambda_handler(sqs_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}    
        len(response["batchItemFailures"]) == partial_count

@pytest.mark.parametrize(
    "bodies,                is_partial,     is_parallel,    partial_count,  status_code",[
    #-----------------------------------------------------------------------------------#
    (["OK", "OK", "OK"],       False,          False,          0,              200), # one event path not match method match
    (["OK", "OK", "OK"],       False,          True,           0,              200), # one event path not match method match
    (["Ok", "OK", "OK"],       True,           False,          0,              200), # one event path not match method match
    (["Ok", "OK", "OK"],       True,           True,           0,              200), # one event path not match method match
    (["Fail", "OK", "OK"],     False,          False,          0,              500), # one event path not match method match
    (["Fail", "OK", "OK"],     False,          True,           0,              500), # one event path not match method match
    (["Fail", "OK", "OK"],     True,           False,          3,              200), # one event path not match method match
    (["Fail", "OK", "OK"],     True,           True,           3,              200), # one event path not match method match
    ])
def test_non_blocking_sqs_async_parallel(app, sqs_event, bodies, partial_count, is_partial, status_code, is_parallel):
    
    @app.aws.on_sqs(names="test_sqs", batch=is_partial, parallel=is_parallel)
    async def s3_handler():
        await asyncio.sleep(1)
        if request.text == "Fail":
            return Response(content="Record Failed", status_code=500)
        return True

    ref_record = sqs_event["Records"][0].copy()
    sqs_event["Records"] = []
    context = {}
    queue_name = "test_sqs"
    for body in bodies:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
        record["body"] = body
        sqs_event["Records"].append(record)
    
    start_time = datetime.now()
    if is_partial == False:
        if status_code != 200:
            with pytest.raises(Exception) as ex:
                response = app.aws_lambda_handler(sqs_event, context)
            assert ex.typename == "Exception"
            assert "Internal Server Error" in ex.value.args[0]
        else:
            response = app.aws_lambda_handler(sqs_event, context)
            assert response["statusCode"] == 200
            assert response["body"] == {}
    else:
        response = app.aws_lambda_handler(sqs_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}    
        len(response["batchItemFailures"]) == partial_count
    end_time = datetime.now()
    time_difference = end_time - start_time
    
    if is_parallel:
        assert time_difference.total_seconds() < 3
    else:
        if status_code == 200:
            assert time_difference.total_seconds() >= 3   
        else:
            assert time_difference.total_seconds() < 3

@pytest.mark.parametrize(
    "bodies,                is_partial,     is_parallel,    partial_count,  status_code",[
    #-----------------------------------------------------------------------------------#
    (["OK", "OK", "OK"],       False,          False,          0,              200), # one event path not match method match
    (["OK", "OK", "OK"],       False,          True,           0,              200), # one event path not match method match
    (["Ok", "OK", "OK"],       True,           False,          0,              200), # one event path not match method match
    (["Ok", "OK", "OK"],       True,           True,           0,              200), # one event path not match method match
    (["Fail", "OK", "OK"],     False,          False,          0,              500), # one event path not match method match
    (["Fail", "OK", "OK"],     False,          True,           0,              500), # one event path not match method match
    (["Fail", "OK", "OK"],     True,           False,          3,              200), # one event path not match method match
    (["Fail", "OK", "OK"],     True,           True,           3,              200), # one event path not match method match
    ])
def test_blocking_sqs_async_parallel(app, sqs_event, bodies, is_partial, is_parallel, partial_count, status_code):
    
    @app.aws.on_sqs(names="test_sqs", batch=is_partial, parallel=is_parallel)
    def s3_handler():
        time.sleep(1)
        if request.text == "Fail":
            return Response(content="Record Failed", status_code=500)
        return True

    ref_record = sqs_event["Records"][0].copy()
    sqs_event["Records"] = []
    context = {}
    queue_name = "test_sqs"
    for body in bodies:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
        record["body"] = body
        sqs_event["Records"].append(record)
    
    start_time = datetime.now()
    if is_partial == False:
        if status_code != 200:
            with pytest.raises(Exception) as ex:
                response = app.aws_lambda_handler(sqs_event, context)
            assert ex.typename == "Exception"
            assert "Internal Server Error" in ex.value.args[0]
        else:
            response = app.aws_lambda_handler(sqs_event, context)
            assert response["statusCode"] == 200
            assert response["body"] == {}
    else:
        response = app.aws_lambda_handler(sqs_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}    
        len(response["batchItemFailures"]) == partial_count
    end_time = datetime.now()
    time_difference = end_time - start_time
    
    if status_code == 200:
        assert time_difference.total_seconds() >= 3   
    else:
        if is_parallel:
            assert time_difference.total_seconds() >= 3
        else:
            assert time_difference.total_seconds() < 3

@pytest.mark.parametrize(
    "bodies,                is_partial,     is_parallel,    partial_count,  status_code",[
    #-----------------------------------------------------------------------------------#
    (["OK", "OK", "OK"],       False,          False,          0,              200), # one event path not match method match
    (["OK", "OK", "OK"],       False,          True,           0,              200), # one event path not match method match
    (["Ok", "OK", "OK"],       True,           False,          0,              200), # one event path not match method match
    (["Ok", "OK", "OK"],       True,           True,           0,              200), # one event path not match method match
    (["Fail", "OK", "OK"],     False,          False,          0,              500), # one event path not match method match
    (["Fail", "OK", "OK"],     False,          True,           0,              500), # one event path not match method match
    (["Fail", "OK", "OK"],     True,           False,          3,              200), # one event path not match method match
    (["Fail", "OK", "OK"],     True,           True,           3,              200), # one event path not match method match
    ])
def test_asyncify_blocking_sqs_async_parallel(app, sqs_event, bodies, partial_count, is_partial, status_code, is_parallel):
    
    @app.aws.on_sqs(names="test_sqs", batch=is_partial, parallel=is_parallel)
    @asyncify
    def s3_handler():
        time.sleep(1)
        if request.text == "Fail":
            return Response(content="Record Failed", status_code=500)
        return True

    ref_record = sqs_event["Records"][0].copy()
    sqs_event["Records"] = []
    context = {}
    queue_name = "test_sqs"
    for body in bodies:
        record = ref_record.copy()
        record["eventSourceARN"] = f"arn:aws:sqs:us-east-2:123456789012:{queue_name}"
        record["body"] = body
        sqs_event["Records"].append(record)
    
    start_time = datetime.now()
    if is_partial == False:
        if status_code != 200:
            with pytest.raises(Exception) as ex:
                response = app.aws_lambda_handler(sqs_event, context)
            assert ex.typename == "Exception"
            assert "Internal Server Error" in ex.value.args[0]
        else:
            response = app.aws_lambda_handler(sqs_event, context)
            assert response["statusCode"] == 200
            assert response["body"] == {}
    else:
        response = app.aws_lambda_handler(sqs_event, context)
        assert response["statusCode"] == 200
        assert response["body"] == {}    
        len(response["batchItemFailures"]) == partial_count
    end_time = datetime.now()
    time_difference = end_time - start_time
    
    if is_parallel:
        assert time_difference.total_seconds() < 3
    else:
        if status_code == 200:
            assert time_difference.total_seconds() >= 3   
        else:
            assert time_difference.total_seconds() < 3
