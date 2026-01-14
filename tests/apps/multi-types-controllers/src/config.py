import os
import re
from enum import Enum

REGION = os.environ.get("REGION", "eu-west-1")
STAGE = os.getenv("STAGE", "development")
APPLICATION_NAME = os.getenv("AWS_LAMBDA_FUNCTION_NAME", f"Lambda-Multi-Types-Controllers-{STAGE}")
LOCAL_TIMEZONE = os.getenv("LOCAL_TIMEZONE", "Europe/Warsaw")

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------
# version of the API. Default v1
VERSION = os.getenv("VERSION", "v1")