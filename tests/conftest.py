import os
import pytest
from cloudx import ASGICore, AWSMiddleware, CloudX
from cloudx.asgi import Router

pytest_plugins = ["pytest_asyncio"]
def pytest_configure(config):
    config.option.asyncio_mode = "auto"

@pytest.fixture
def app() -> CloudX:
    os.environ["AWS_LAMBDA_FUNCTION_NAME"] = "test"
    ASGICore.reset_instance()
    Router.reset_instance()
    AWSMiddleware.reset_instance()
    CloudX.reset_instance()
    cloud_event_app = CloudX(ASGICore(), {"aws": AWSMiddleware(ASGICore())}) # Initialize the cloud events middleware

    return cloud_event_app
     
   

