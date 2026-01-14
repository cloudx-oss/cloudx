import json
import pytest
from datetime import datetime
from cloudx import CloudX, request

@pytest.fixture
def app():
    """Create a test CloudX app instance."""
    return CloudX()

def test_datetime_response(app):
    """Test that datetime objects can be properly serialized in responses."""
    
    dt = datetime(2023, 1, 1, 0, 0)
    
    @app.route("/datetime", methods=["GET"])
    async def datetime_route():
        return dt
    
    @app.route("/datetime-dict", methods=["GET"])
    async def datetime_dict_route():
        return {"date": dt}
    
    @app.route("/datetime-list", methods=["GET"])
    async def datetime_list_route():
        return [dt]
    
    # Create a properly formatted API Gateway v2 event
    event = {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": "/datetime",
        "rawQueryString": "",
        "headers": {
            "content-length": "0",
            "x-forwarded-proto": "https",
            "x-forwarded-port": "443",
            "host": "example.execute-api.us-east-1.amazonaws.com",
            "user-agent": "test-agent"
        },
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "api-id",
            "domainName": "example.execute-api.us-east-1.amazonaws.com",
            "domainPrefix": "example",
            "http": {
                "method": "GET",
                "path": "/datetime",
                "protocol": "HTTP/1.1",
                "sourceIp": "127.0.0.1",
                "userAgent": "test-agent"
            },
            "requestId": "request-id",
            "routeKey": "$default",
            "stage": "$default"
        },
        "isBase64Encoded": False
    }
    
    context = {}
    response = app.aws_lambda_handler(event, context)
    
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == "2023-01-01T00:00:00"
    
    # Test with dict containing datetime
    event["rawPath"] = "/datetime-dict"
    event["requestContext"]["http"]["path"] = "/datetime-dict"
    
    response = app.aws_lambda_handler(event, context)
    
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"date": "2023-01-01T00:00:00"}
    
    # Test datetime in list
    event["requestContext"]["http"]["path"] = "/datetime-list"
    event["rawPath"] = "/datetime-list"
    response = app.aws_lambda_handler(event, context)
    
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == ["2023-01-01T00:00:00"] 