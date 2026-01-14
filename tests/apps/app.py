import glob
import os
import subprocess
import sys
from cloudx import x

# Running tests via makefile
APP_MODE = os.getenv("APP_MODE", "").lower()
if APP_MODE == "test":
    try:
        # Run `make test` from the workspace root and exit with its status
        exit_code = subprocess.call(["make", "test"], cwd=os.getcwd())
        sys.exit(exit_code)
    except FileNotFoundError:
        print("make not found on PATH", file=sys.stderr)
        sys.exit(127)

sys.path.extend(glob.glob("apps/*"))
x.boot(glob.glob('apps/*/src'))

def handler(event, context):
    return x.aws_lambda_handler(event, context)
