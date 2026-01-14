"""Performance harness for sample CloudX apps packaged under tests/apps."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List
from httpx import AsyncClient, ASGITransport

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PERFORMANCE_ROOT = Path(__file__).resolve().parent / "apps"
ONLY_CLOUDX_ROOT = PERFORMANCE_ROOT / "only-cloudx"
ROUTE_CONTROLLER_ROOT = PERFORMANCE_ROOT / "route-controller"
MULTI_TYPES_ROOT = PERFORMANCE_ROOT / "multi-types-controllers"
SUBPROCESS_MODULE_ONLY_CLOUDX = "_perf_app_only_cloudx"
SUBPROCESS_MODULE_ROUTE_CONTROLLER = "_perf_app_route_controller"
SUBPROCESS_MODULE_MULTI_TYPES = "_perf_app_multi_types"
SUBPROCESS_MODULE_ALL_APPS = "_perf_app_all_apps"
PERFORMANCE_APP_ROOTS = {
    ONLY_CLOUDX_ROOT.resolve(),
    ROUTE_CONTROLLER_ROOT.resolve(),
    MULTI_TYPES_ROOT.resolve(),
}

RUNS_PER_APP = 5


@dataclass(frozen=True)
class AppPerfConfig:
    name: str
    root: Path
    module_name: str
    lambda_name_template: str
    max_time_ms: float
    max_memory_mib: float
    route_path: str | None = None
    route_method: str | None = None


def _purge_performance_modules() -> None:
    """Drop cached modules sourced from the packaged performance apps."""
    for name, module in list(sys.modules.items()):
        module_file = getattr(module, "__file__", None)
        if not module_file:
            continue
        try:
            module_path = Path(module_file).resolve()
        except FileNotFoundError:
            continue
        if any(module_path.is_relative_to(root) for root in PERFORMANCE_APP_ROOTS):
            sys.modules.pop(name, None)


@pytest.fixture
def _cloudx_cleanup():
    """Ensure CloudX singletons are reset between runs."""
    from cloudx import ASGICore, AWSMiddleware, CloudX
    from cloudx.asgi import Router

    try:
        yield
    finally:
        ASGICore.reset_instance()
        Router.reset_instance()
        AWSMiddleware.reset_instance()
        CloudX.reset_instance()
        for module_name in (
            SUBPROCESS_MODULE_ONLY_CLOUDX,
            SUBPROCESS_MODULE_ROUTE_CONTROLLER,
            SUBPROCESS_MODULE_MULTI_TYPES,
        ):
            sys.modules.pop(module_name, None)
        _purge_performance_modules()


def _run_app_boot_measurement(config: AppPerfConfig, stage: str) -> dict[str, float | None]:
    expected_app_name = config.lambda_name_template.format(stage=stage)
    env = os.environ.copy()
    env["STAGE"] = stage
    env["AWS_LAMBDA_FUNCTION_NAME"] = expected_app_name
    existing_pythonpath = env.get("PYTHONPATH", "")
    project_root_str = str(PROJECT_ROOT)
    env["PYTHONPATH"] = (
        project_root_str
        if not existing_pythonpath
        else f"{project_root_str}{os.pathsep}{existing_pythonpath}"
    )

    route_path_literal = repr(config.route_path) if config.route_path else "None"
    route_method_literal = repr(config.route_method) if config.route_method else "None"

    script = textwrap.dedent(
        f"""
        import importlib.util
        import json
        import sys
        import time
        import tracemalloc
        import asyncio
        from pathlib import Path

        project_root = Path({str(PROJECT_ROOT)!r})
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))

        app_root = Path({str(config.root.resolve())!r})
        app_path = app_root / "app.py"

        tracemalloc.start()
        mem_before, _ = tracemalloc.get_traced_memory()
        start_time = time.perf_counter()

        spec = importlib.util.spec_from_file_location("{config.module_name}", app_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules["{config.module_name}"] = module
        spec.loader.exec_module(module)

        elapsed = time.perf_counter() - start_time
        mem_after, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        from cloudx.asgi import Router
        from cloudx.methods import Method

        config_module = sys.modules.get("src.config")
        app_name = getattr(config_module, "APPLICATION_NAME", None) if config_module else None

        route_status_code = None
        route_path = {route_path_literal}
        route_method = {route_method_literal}
        if route_path and route_method:
            http_method = Method[route_method]
            handler, params, _ = Router().match(route_path, http_method)
            if handler is None:
                raise AssertionError(f"route {{route_path}} not registered")

            async def _invoke_via_transport():
                from httpx import AsyncClient, ASGITransport

                transport = ASGITransport(app=module.x)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    response = await client.request(http_method, route_path)
                    return response.status_code

            route_status_code = asyncio.run(_invoke_via_transport())

        print(
            json.dumps(
                {{
                    "elapsed": elapsed,
                    "mem_before": mem_before,
                    "mem_after": mem_after,
                    "peak": peak,
                    "app_name": app_name,
                    "route_status_code": route_status_code,
                }}
            )
        )
        """
    )

    completed = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        cwd=str(config.root),
        env=env,
        check=True,
    )

    stdout = completed.stdout.strip()
    if not stdout:
        raise AssertionError("No output received from measurement subprocess")

    last_line = stdout.splitlines()[-1]
    try:
        data = json.loads(last_line)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"Failed to parse measurement output:\n{stdout}") from exc

    data["expected_app_name"] = expected_app_name
    return data


def _print_metrics(name: str, metrics: Dict[str, Any]) -> None:
    if metrics.get("elapsed_ms") is not None:
        elapsed_ms = metrics["elapsed_ms"] or 0.0
    else:
        elapsed_ms = (metrics.get("elapsed") or 0.0) * 1000

    mem_before_mib = (
        metrics.get("mem_before_mib")
        if metrics.get("mem_before_mib") is not None
        else (metrics.get("mem_before") or 0.0) / (1024 * 1024)
    )
    mem_after_mib = (
        metrics.get("mem_after_mib")
        if metrics.get("mem_after_mib") is not None
        else (metrics.get("mem_after") or 0.0) / (1024 * 1024)
    )
    peak_mib = (
        metrics.get("peak_mib")
        if metrics.get("peak_mib") is not None
        else (metrics.get("peak") or 0.0) / (1024 * 1024)
    )
    print(
        f"{name} boot metrics: "
        f"elapsed={elapsed_ms:.2f} ms, "
        f"mem_before={mem_before_mib:.2f} MiB, "
        f"mem_after={mem_after_mib:.2f} MiB, "
        f"peak={peak_mib:.2f} MiB"
    )


ONLY_CLOUDX_CONFIG = AppPerfConfig(
    name="only-cloudx",
    root=ONLY_CLOUDX_ROOT,
    module_name=SUBPROCESS_MODULE_ONLY_CLOUDX,
    lambda_name_template="Lambda-Only-CloudX-{stage}",
    max_time_ms=300.0,
    max_memory_mib=15.0,
)

ROUTE_CONTROLLER_CONFIG = AppPerfConfig(
    name="route-controller",
    root=ROUTE_CONTROLLER_ROOT,
    module_name=SUBPROCESS_MODULE_ROUTE_CONTROLLER,
    lambda_name_template="Lambda-Route-Controller-{stage}",
    max_time_ms=300.0,
    max_memory_mib=15.0,
    route_path="/route-controller/test",
    route_method="get",
)

MULTI_TYPES_CONFIG = AppPerfConfig(
    name="multi-types-controllers",
    root=MULTI_TYPES_ROOT,
    module_name=SUBPROCESS_MODULE_MULTI_TYPES,
    lambda_name_template="Lambda-Multi-Types-Controllers-{stage}",
    max_time_ms=300.0,
    max_memory_mib=15.0,
    route_path="/multi-types/http/multi-route-1",
    route_method="get",
)

def _assert_app_performance(
    config: AppPerfConfig,
    stage: str,
    record_property,
) -> List[Dict[str, Any]]:
    expected_app_name = config.lambda_name_template.format(stage=stage)
    run_summaries: List[Dict[str, Any]] = []

    for run_index in range(1, RUNS_PER_APP + 1):
        metrics = _run_app_boot_measurement(config, stage)

        elapsed_s = metrics["elapsed"]
        peak_bytes = metrics["peak"]

        elapsed_ms = elapsed_s * 1000 if elapsed_s is not None else None
        peak_mib = (
            peak_bytes / (1024 * 1024) if peak_bytes is not None else None
        )

        assert (
            elapsed_ms is not None and elapsed_ms <= config.max_time_ms
        ), (
            f"{config.name} run {run_index}/{RUNS_PER_APP} took "
            f"{elapsed_ms:.2f} ms, expected <= {config.max_time_ms:.0f} ms"
        )
        assert (
            peak_mib is not None and peak_mib <= config.max_memory_mib
        ), (
            f"{config.name} run {run_index}/{RUNS_PER_APP} used "
            f"{peak_mib:.2f} MiB, expected <= {config.max_memory_mib:.0f} MiB"
        )

        #assert metrics["app_name"] == expected_app_name

        mem_before = metrics["mem_before"] or 0
        mem_after = metrics["mem_after"] or 0

        metrics_fmt: Dict[str, Any] = {
            "run_index": run_index,
            "elapsed_ms": elapsed_ms,
            "mem_before": mem_before,
            "mem_after": mem_after,
            "peak": peak_bytes,
            "mem_before_mib": mem_before / (1024 * 1024),
            "mem_after_mib": mem_after / (1024 * 1024),
            "peak_mib": peak_mib,
            "app_name": metrics["app_name"],
            "route_status_code": metrics.get("route_status_code"),
            "raw_metrics": metrics,
        }

        _print_metrics(
            f"{config.name} run {run_index}/{RUNS_PER_APP}",
            metrics_fmt,
        )

        run_summaries.append(metrics_fmt)

    record_property(f"{config.name}_runs", run_summaries)
    record_property(
        f"{config.name}_worst_elapsed_ms",
        max(summary["elapsed_ms"] for summary in run_summaries),
    )
    record_property(
        f"{config.name}_worst_peak_mib",
        max(summary["peak_mib"] for summary in run_summaries),
    )

    return run_summaries


def test_only_cloudx_boot_performance(record_property, monkeypatch, _cloudx_cleanup):
    stage = os.environ.get("STAGE", "development")
    monkeypatch.setenv("STAGE", stage)

    _assert_app_performance(ONLY_CLOUDX_CONFIG, stage, record_property)


def test_route_controller_boot_performance(record_property, monkeypatch, _cloudx_cleanup):
    stage = os.environ.get("STAGE", "development")
    monkeypatch.setenv("STAGE", stage)

    runs = _assert_app_performance(ROUTE_CONTROLLER_CONFIG, stage, record_property)
    assert all(run.get("route_status_code") == 200 for run in runs)


def test_multi_types_boot_performance(record_property, monkeypatch, _cloudx_cleanup):
    stage = os.environ.get("STAGE", "development")
    monkeypatch.setenv("STAGE", stage)

    runs = _assert_app_performance(MULTI_TYPES_CONFIG, stage, record_property)
    assert all(run.get("route_status_code") == 200 for run in runs)

@pytest.mark.parametrize("_", range(5))  # Run the test 5 times
def test_cloudx_import_performance(_):
    script = """
import time
start = time.perf_counter()

import cloudx

end = time.perf_counter()
print((end - start) * 1000)  # Convert to milliseconds
"""
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    import_time = float(result.stdout.strip())

    assert import_time < 100, f"Import took {import_time:.2f} ms, which is too long!"


@pytest.mark.parametrize("_", range(5))  # Run the test 5 times
def test_cloudx_import_memory_performance(_):
    script = """
import tracemalloc

tracemalloc.start()
import cloudx  # noqa: F401
current, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
print(peak / (1024 * 1024))
"""
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True)
    memory_usage = float(result.stdout.strip() or 0.0)

    assert memory_usage < 10, f"Import took {memory_usage:.2f} MB, which is too high!"

@pytest.mark.asyncio
@pytest.mark.parametrize("_", range(5))  # Run the test 5 times
async def test_cloudx_wiring_rest_performance(_):
    os.environ["AWS_LAMBDA_FUNCTION_NAME"] = "test"
    script = """
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.abspath(os.path.join(os.getcwd(), '../../../')))

start = time.perf_counter()

from cloudx import x, Response

@x.route(path="/wiring-ping", methods=["post", "get", "put", "delete"])
def gateway():
    return Response(content={"status": "ok"}, status_code=200)

elapsed_ms = (time.perf_counter() - start) * 1000

async def _invoke():
    from httpx import AsyncClient, ASGITransport

    transport = ASGITransport(app=x)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get('/wiring-ping')
        return response.status_code

status_code = asyncio.run(_invoke())
print(json.dumps({"import_time_ms": elapsed_ms, "status_code": status_code}))
"""
    working_dir = os.path.dirname(os.path.abspath(__file__))
    env = os.environ.copy()
    env['PYTHONPATH'] = f"{os.getcwd()}:{working_dir}"
    result = subprocess.run(
        [sys.executable, "-c", script], 
        capture_output=True, 
        text=True,
        cwd=working_dir,  # Set working directory
        env=env
    )
    
    stdout = result.stdout.strip()
    metrics = json.loads(stdout.splitlines()[-1]) if stdout else {}
    import_time = metrics.get("import_time_ms", 0.0)
    status_code = metrics.get("status_code")
    assert status_code == 200
    assert import_time < 100, f"Import took {import_time:.2f} ms, which is too long!"
