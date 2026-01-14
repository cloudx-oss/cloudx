import json
import os

import boto3
import pytest

from src.config import REGION, STAGE