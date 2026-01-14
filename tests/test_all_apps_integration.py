import os
from pathlib import Path

import pytest
from httpx import AsyncClient, ASGITransport

from cloudx import ASGICore, AWSMiddleware, CloudX, x
from cloudx.asgi import Router

APPS_ROOT = Path(__file__).resolve().parent / "apps"
ONLY_CLOUDX_ROOT = APPS_ROOT / "only-cloudx" / "src"
ROUTE_CONTROLLER_ROOT = APPS_ROOT / "route-controller" / "src"
MULTI_TYPES_ROOT = APPS_ROOT / "multi-types-controllers" / "src"


@pytest.fixture(autouse=True)
def reset_cloudx():
    ASGICore.reset_instance()
    Router.reset_instance()
    AWSMiddleware.reset_instance()
    CloudX.reset_instance()
    yield
    ASGICore.reset_instance()
    Router.reset_instance()
    AWSMiddleware.reset_instance()
    CloudX.reset_instance()


@pytest.mark.asyncio
async def test_all_apps_routes(monkeypatch):
    monkeypatch.setenv("STAGE", "development")

    import glob
    import os
    import sys

    os.environ["AWS_LAMBDA_FUNCTION_NAME"] = "Lambda-All-Apps-development"

    sys.path.extend(glob.glob("tests/apps/*"))
    dirs = [os.path.abspath(d) for d in glob.glob("tests/apps/*/src") if os.path.isdir(d)]
    x.boot(dirs)


    transport = ASGITransport(app=x)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/route-controller/test")
        assert response.status_code == 200
        payload = response.json()
        assert payload["application_name"].startswith("Lambda-All-Apps-development")
        assert payload["requested_url"] == "test"

        for idx in range(1, 11):
            route_path = f"/multi-types/http/multi-route-{idx}"
            response = await client.get(route_path)
            assert response.status_code == 200
            payload = response.json()
            assert payload["identifier"] == f"multi-route-{idx}"
            assert payload["category"] == "http-route"
