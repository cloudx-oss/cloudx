import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import List

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PERFORMANCE_ROOT = PROJECT_ROOT / "tests" / "apps"

ENTRYPOINTS: List[tuple[Path, str]] = [
    (PERFORMANCE_ROOT / "only-cloudx" / "app.py", "Lambda-Only-CloudX-development"),
    (PERFORMANCE_ROOT / "route-controller" / "app.py", "Lambda-Route-Controller-development"),
    (PERFORMANCE_ROOT / "multi-types-controllers" / "app.py", "Lambda-Multi-Types-Controllers-development"),
]
ENTRYPOINT_IDS = [entrypoint.parent.name for entrypoint, _ in ENTRYPOINTS]

MAX_COLD_START_MS = 350.0
MAX_COLD_START_PEAK_MIB = 20.0


def _run_cold_start(entrypoint: Path, lambda_name: str) -> dict[str, float]:
    script = textwrap.dedent(
        f"""
        import importlib.util
        import json
        import os
        import time
        import tracemalloc
        from pathlib import Path

        app_path = Path({repr(str(entrypoint))})
        os.environ.setdefault("AWS_LAMBDA_FUNCTION_NAME", {repr(lambda_name)})
        os.environ.setdefault("STAGE", "development")

        tracemalloc.start()
        start = time.perf_counter()
        spec = importlib.util.spec_from_file_location("_lambda_entry", app_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        elapsed = time.perf_counter() - start
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(json.dumps({{
            "elapsed": elapsed,
            "peak": peak,
        }}))
        """
    )

    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join(
        p for p in [str(PROJECT_ROOT), existing_pythonpath] if p
    )

    completed = subprocess.run(
        [sys.executable, "-S", "-c", script],
        capture_output=True,
        text=True,
        cwd=str(entrypoint.parent),
        env=env,
        check=True,
    )

    stdout = completed.stdout.strip()
    if not stdout:
        raise AssertionError("Cold start script produced no output")
    try:
        metrics = json.loads(stdout.splitlines()[-1])
    except json.JSONDecodeError as exc:
        raise AssertionError(f"Unable to parse metrics output:\n{stdout}") from exc
    return metrics


@pytest.mark.parametrize("entrypoint,lambda_name", ENTRYPOINTS, ids=ENTRYPOINT_IDS)
def test_cold_start_latency(entrypoint: Path, lambda_name: str):
    metrics = _run_cold_start(entrypoint, lambda_name)
    elapsed = metrics["elapsed"]
    peak_mib = metrics["peak"] / (1024 * 1024)

    elapsed_ms = elapsed * 1000
    assert elapsed_ms <= MAX_COLD_START_MS, (
        f"Cold start for {lambda_name} took {elapsed_ms:.2f} ms, "
        f"expected <= {MAX_COLD_START_MS:.0f} ms"
    )
    assert peak_mib <= MAX_COLD_START_PEAK_MIB, (
        f"Cold start peak memory for {lambda_name} was {peak_mib:.2f} MiB, "
        f"expected <= {MAX_COLD_START_PEAK_MIB:.0f} MiB"
    )
