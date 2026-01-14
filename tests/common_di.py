import os
import sys
from pathlib import Path
from abc import ABC, abstractmethod

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

MODULES_TO_RESET = [
    "cloudx",
    "cloudx.utils",
    "cloudx.utils.inject",
    "cloudx.utils.bootstrap",
    "cloudx.utils.teardown",
    "cloudx.utils.container",
    "cloudx.middlewares",
    "cloudx.middlewares.aws_lambda_extensions",
]


def reset_cloudx_modules() -> None:
    for module_name in MODULES_TO_RESET:
        if module_name in sys.modules:
            del sys.modules[module_name]


reset_cloudx_modules()

from cloudx.utils.container import Container  # noqa: E402


class Service:
    pass


class LazyService:
    def __init__(self):
        raise Exception("Service Not Ready!")

    def greet(self):
        return "Hello from LazyService!"


class Dependency:
    def greet(self):
        return "Hello from Dependency!"


class DependencyA:
    def greet(self):
        return "Hello from A!"


class DependencyB:
    def greet(self):
        return "Hello from B!"


class AbstractService(ABC):
    @abstractmethod
    def greet(self):
        raise NotImplementedError


class ConcreteServiceA(AbstractService):
    def greet(self):
        return "Hello from ConcreteService A!"


class ConcreteServiceB(AbstractService):
    def greet(self):
        return "Hello from ConcreteService B!"


class OuterDependency:
    def greet(self):
        return "Hello from Outer Dependency!"


def greet():
    return "Hello from greet!"


def reset_container_state() -> Container:
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False
    return container
