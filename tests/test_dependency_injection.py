import os
import sys
from pathlib import Path

import pytest
from httpx import AsyncClient, ASGITransport

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from common_di import (
    Container,
    Service,
    LazyService,
    Dependency,
    DependencyA,
    DependencyB,
    AbstractService,
    ConcreteServiceA,
    ConcreteServiceB,
    OuterDependency,
    greet,
    reset_container_state,
)

from cloudx.utils import bind, inject


@pytest.fixture(autouse=True)
def reset_container():
    container = reset_container_state()
    container.profile = os.environ.get("PROFILE", "")
    return container
# Test Container Service Registration and Resolution
@pytest.mark.parametrize(
    "identifier,                service", [
    #-------------------------------------------#
    (Dependency,        lambda: "Hello, World!"),
    ("hello_world",     lambda: "Hello, World!"),                                             
])
def test_register_and_resolve_service(identifier, service):
    bind(identifier, service)
    result = Container()._resolve(identifier)
    assert result() if callable(result) else result == "Hello, World!"

# Test Singleton Service Behavior
@pytest.mark.parametrize(
    "identifier,                service", [
    #------------------------------------------#
    (Service,               Service),
    ("service",             Service),
    (Service, lambda:       Service()),
    ("lambda_service",      lambda: Service()),
    ])
def test_singleton_behavior(identifier, service):
    bind(identifier, service, singleton=True)
    instance1 = Container()._resolve(identifier)
    instance2 = Container()._resolve(identifier)
    assert instance1 is instance2

# Test Non-Singleton Service Behavior
@pytest.mark.parametrize(
    "identifier,                    service", [
    #--------------------------------------------#
    (Service,                   Service),
    ("service",                 Service),
    (Service, lambda:           Service()),
    ("lambda_service",          lambda: Service()),
    ])
def test_non_singleton_behavior(identifier, service):
    bind(identifier, service)
    instance1 = Container()._resolve(identifier)
    instance2 = Container()._resolve(identifier)
    assert instance1 != instance2

# Test Lazy load of the class
@pytest.mark.parametrize(
    "identifier,          service,          singleton", [
    #---------------------------------------------------#
    (LazyService,       LazyService,            True),
    (LazyService,       LazyService,            False),
    (LazyService,       lambda: LazyService(),  True),
    (LazyService,       lambda: LazyService(),  False),
    ])
def test_lazy_initialization(identifier, service, singleton):
    @inject()
    def func(lazy_service: LazyService):
        return True
    
    bind(identifier, service, singleton=singleton)

    # no exception was thrown

    with pytest.raises(Exception) as ex:
        func()
    
    assert ex.typename == "Exception"
    assert "Service Not Ready!" in ex.value.args[0]

# Test Inject Decorator for Functions
@pytest.mark.parametrize(
    "identifier,       service,             service_names", [
    #-------------------------------------------------------#
    (Dependency,    Dependency,                 None),
    (Dependency,    lambda: Dependency(),       None),
    ("dependency",  Dependency,                 "dependency"),
    ("dependency",  lambda: Dependency(),       "dependency"),
    ])
def test_inject_decorator_to_function(identifier, service, service_names):    
    @inject(service_names)
    def test_function(dependency: Dependency):
        return dependency.greet()

    bind(identifier, service)
    result = test_function()
    assert result == "Hello from Dependency!"
    
# Test Inject Decorator for Classes
@pytest.mark.parametrize(
    "identifier,       service,             service_names", [
    #-------------------------------------------------------#
    (Dependency,    Dependency,                 None),
    (Dependency,    lambda: Dependency(),       None),
    ("dependency",  Dependency,                 "dependency"),
    ("dependency",  lambda: Dependency(),       "dependency"),
    ])
def test_inject_decorator_to_class(identifier, service, service_names):
    @inject(service_names)
    class TestClass:
        def __init__(self, dependency: Dependency):
            self.dependency = dependency
    
    bind(identifier, service)
    instance = TestClass()
    assert instance.dependency.greet() == "Hello from Dependency!"

# Test Injection Decorator for Nested Classes
@pytest.mark.parametrize(
    "identifier,            service,            service_names", [
    #-----------------------------------------------------------#
    (OuterDependency,   OuterDependency,            None),
    (OuterDependency,   lambda: OuterDependency(),  None),
    ("dependency",      OuterDependency,            "dependency"),
    ("dependency",      lambda: OuterDependency(),  "dependency"),
    ])
def test_injection_decorator_to_nested_classes(identifier, service, service_names):
    class TestClass:
        @inject(service_names)
        class InnerClass:
            def __init__(self, outer: OuterDependency):
                self.outer = outer

    bind(identifier, service)
    inner_instance = TestClass.InnerClass()
    assert inner_instance.outer.greet() == "Hello from Outer Dependency!"

# Test Injection Decorator for controller Classes
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "identifier,       service,         service_names", [
    #----------------------------------------------------#
    (Dependency,    Dependency,             None),
    (Dependency,    lambda: Dependency(),   None),
    ("dependency",  Dependency,             "dependency"),
    ("dependency",  lambda: Dependency(),   "dependency"),
    ])
async def test_inject_decorator_to_controller_after_route_decorator(app, identifier, service, service_names):
    @app.route("/inject", methods=["GET"])
    @inject(service_names)
    def handler(dependency: Dependency):
        return dependency.greet()

    bind(identifier, service, singleton=False)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/inject")
        assert response.status_code == 200
        assert response.text == "Hello from Dependency!"

# Test Injection Abstract Class as Service
@pytest.mark.parametrize(
    "identifier,            service,            service_identifier", [
    #----------------------------------------------------------------#
    (AbstractService,   ConcreteServiceA,               "A"),
    (AbstractService,   ConcreteServiceB,               "B"),
    ("identifier",      ConcreteServiceA,               "A"),
    ("identifier",      ConcreteServiceB,               "B"),
    (AbstractService,   lambda: ConcreteServiceA(),     "A"),
    ])
def test_injection_abstract_class(identifier, service, service_identifier):
    bind(identifier, service)
    service = Container()._resolve(identifier)
    assert service.greet() == f"Hello from ConcreteService {service_identifier}!"

# Test Inject Decorator for Classes methods
@pytest.mark.parametrize(
    "identifier,       service,             service_names", [
    #-------------------------------------------------------#
    (Dependency,    Dependency,                 None),
    (Dependency,    lambda: Dependency(),       None),
    ("dependency",  Dependency,                 "dependency"),
    ("dependency",  lambda: Dependency(),       "dependency"),
    ])
def test_inject_decorator_to_class_method(identifier, service, service_names):
    class TestClass:
        @inject(service_names)
        def greet(self, dependency: Dependency):
            return dependency.greet()

    bind(identifier, service)
    assert TestClass().greet() == "Hello from Dependency!"

# Test Inject Multiple Dependencies to class
@pytest.mark.parametrize(
    "identifier_a,  service_a,    identifier_b,      service_b,    service_names,       objects", [
    #-------------------------------------------------------------------------------------------------------------------------#
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {}),
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {"a": DependencyA(), "b": DependencyB()}),
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {"a": DependencyA()}),
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {"b": DependencyB()}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {"a": DependencyA(), "b": DependencyB()}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {"a": DependencyA()}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {"b": DependencyB()}),
    ])
def test_inject_multiple_dependencies_to_func(identifier_a, service_a, identifier_b, service_b, service_names, objects):
    @inject(*service_names)
    def test(a: DependencyA, b: DependencyB):
        return f"{a.greet()} and {b.greet()}" 

    bind(identifier_a, service_a)
    bind(identifier_b, service_b)

    test(**objects)
    assert test(**objects) == "Hello from A! and Hello from B!"

# Test Inject Multiple Dependencies to func
@pytest.mark.parametrize(
    "identifier_a,  service_a,  identifier_b,       service_b,     service_names,           objects", [
    #-----------------------------------------------------------------------------------------------------------------------#
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {}),
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {"a": DependencyA(), "b": DependencyB()}),
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {"a": DependencyA()}),
    ("a",           DependencyA,    "b",            DependencyB,    ("a", "b"),     {"b": DependencyB()}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {"a": DependencyA(), "b": DependencyB()}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {"a": DependencyA()}),
    (DependencyA,   DependencyA,    DependencyB,    DependencyB,    (),             {"b": DependencyB()}),
    ])
def test_inject_multiple_dependencies_to_class(identifier_a, service_a, identifier_b, service_b, service_names, objects):
    @inject(*service_names)
    class TestClass:
        def __init__(self, a: DependencyA, b: DependencyB):
            self.a = a
            self.b = b

    bind(identifier_a, service_a)
    bind(identifier_b, service_b)

    instance = TestClass(**objects)
    assert instance.a.greet() == "Hello from A!"
    assert instance.b.greet() == "Hello from B!"

# Test Override Service
@pytest.mark.parametrize(
    "identifier,          service_a,           service_b,                 override", [
    #------------------------------------------------------------------------------#
    (AbstractService,   ConcreteServiceA,   ConcreteServiceB,               True),
    (AbstractService,   ConcreteServiceA,   ConcreteServiceB,               False),
    ("identifier",      ConcreteServiceA,   ConcreteServiceB,               True),
    ("identifier",      ConcreteServiceA,   ConcreteServiceB,               False),
    (AbstractService,   ConcreteServiceA,   lambda: ConcreteServiceB(),     True),
    ])
def test_override_service(identifier, service_a, service_b, override):
    bind(identifier, service_a)
    if override:
        bind(identifier, service_b, override=override)
    else:
        with pytest.raises(Exception) as ex:
            bind(identifier, service_b, override=override)
        assert ex.typename == "Exception"
        assert "identifier" in ex.value.args[0] and "already exist" in ex.value.args[0]

    service = Container()._resolve(identifier)
    
    if override:
        expected = "B"
    else:
        expected = "A"
    assert service.greet() == f"Hello from ConcreteService {expected}!"

# Test resolve primitive values
@pytest.mark.parametrize(
    "identifier,  value", [
    #-------------------------#
    (int,           1),
    ("int2",        2),
    (bool,          True),
    ("bool2",       False),
    (str,           "string"),
    ("str2",        "string2"),
    (float,         1.2),
    ("float2",      2.2),
    ])
def test_injection_primitive_types(identifier, value):    
    bind(identifier, value, singleton=True)
    resolved_val = Container()._resolve(identifier)
    assert resolved_val == value

# Test Inject function
@pytest.mark.parametrize(
    "identifier,        service,                   service_names,       result", [
    #--------------------------------------------------------------------------------------#
    ("dependency",  greet,                          "dependency",   "Hello from greet!"),
    ("dependency",  lambda: Dependency().greet(),   "dependency",   "Hello from Dependency!"),
    ])
def test_injection_lambda_trigger_type(identifier, service, service_names, result):    
    @inject(service_names)
    def test_function(dependency):
        return dependency

    bind(identifier, service)
    res = test_function()
    assert res == result

# test missing service
@pytest.mark.parametrize(
    "identifier,         service", [
    #------------------------------#
    (DependencyA,       Dependency),
    ("dependency",      Dependency),
    ])
def test_missing_service(identifier, service):
    @inject()
    def test_function(greet_provider: Dependency):
        return greet_provider.greet()

    bind(identifier, service)
    with pytest.raises(Exception) as ex:
        result = test_function()

    assert ex.typename == "ValueError"
    assert "Service factory" in ex.value.args[0] and "not found" in ex.value.args[0]
