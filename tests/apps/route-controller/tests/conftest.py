import os
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(BASE_DIR))

@pytest.fixture(scope="session", autouse=True)
def set_environment():
    from cloudx import x
    os.environ.setdefault("PROFILE", "MOCK_AWS")
    x.boot(str(BASE_DIR / "src"))

    
@pytest.fixture()
def aws_lambda_handler():
    from cloudx import x
    return x.aws_lambda_handler
