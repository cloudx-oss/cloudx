import os
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from common_di import (
    Container,
    Service,
    Dependency,
    DependencyA,
    DependencyB,
    reset_container_state,
)

from cloudx.utils import bind, bootstrap, mock_env, inject

os.environ.setdefault("MOCK_ENV", "1")


@pytest.fixture(autouse=True)
def reset_container():
    container = reset_container_state()
    container.profile = os.environ.get("PROFILE", "")
    return container


@pytest.fixture
def mock_env_flag():
    original = os.environ.get("MOCK_ENV")
    os.environ["MOCK_ENV"] = "1"
    try:
        yield
    finally:
        if original is None:
            os.environ.pop("MOCK_ENV", None)
        else:
            os.environ["MOCK_ENV"] = original
# Test Bootstrap Functionality
@pytest.mark.parametrize(
    "profile,           active_profile,                         bootstrap_func,                                    identifier,         bootstrapped_result", [
    #------------------------------------------------------------------------------------------------------------------------------------------------------#
    ("test_profile",    "test_profile",     lambda: bind("bootstrapped_service", lambda: "Bootstrapped!"),   "bootstrapped_service",     "Bootstrapped!"),
    ("other_profile",   "test_profile",     lambda: bind("bootstrapped_service", lambda: "Bootstrapped!"),   "bootstrapped_service",     None),
    ])
def test_bootstrap_functionality(profile, active_profile, bootstrap_func, identifier, bootstrapped_result):
    os.environ["PROFILE"] = active_profile
    
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False
    
    container._profiles = [active_profile]

    @bootstrap(profile)
    def initialize():
        bootstrap_func()
    
    if bootstrapped_result is not None:
        result = Container()._resolve(identifier)
        assert result == bootstrapped_result
    else:
        with pytest.raises(ValueError, match=f"Service factory '{identifier}' not found"):
            Container()._resolve(identifier)

# Test Profiles with Injected Services
@pytest.mark.parametrize(
    "profile,           active_profile,  service_identifier,       service,                     injected", [
    #--------------------------------------------------------------------------------------------------------------#
    ("test_profile",    "test_profile",     "dependency",       lambda: Dependency(),     "Hello from Dependency!"),
    ("test_profile",    "another_profile",  "dependency",       lambda: Dependency(),     None),
    ])
def test_profiles_with_injected_services(profile, active_profile, service_identifier, service, injected):
    os.environ["PROFILE"] = active_profile

    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    @bootstrap(profile)
    def initialize():
        bind(service_identifier, service)

    if injected:
        @inject(service_identifier)
        def test_function(dependency: Dependency):
            return dependency.greet()

        assert test_function() == injected
    else:
        with pytest.raises(ValueError, match=f"Service factory '{service_identifier}' not found"):
            @inject(service_identifier)
            def test_function(dependency: Dependency):
                return dependency.greet()

            test_function()


def test_profiles_setter_avoids_duplicate_entries():
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    original_profiles = list(container._profiles)
    try:
        container._profiles = ["dev"]
        container.profiles = ["dev", "stage"]
        assert container.profiles == ["dev", "stage"]

        container.profiles = "stage,prod"
        assert container.profiles == ["dev", "stage", "prod"]
    finally:
        container._profiles = original_profiles


# Test Bootstrap with Multiple Functions
@pytest.mark.parametrize(
    "profile,           active_profile,         identifiers,                expected_results,           profile_override", [
    #------------------------------------------------------------------------------------------------------------------------#
    ("test_profile",    "test_profile", ["service_one", "service_two"], ["Service One!", "Service Two!"],   None),
    ("another_profile", "test_profile", ["service_one", "service_two"], [None, "Service Two!"],             None),
    ("another_profile", "test_profile", ["service_one", "service_two"], [None, None],                       "test_profile_2"),
    ])
def test_bootstrap_multiple_functions(profile, active_profile, identifiers, expected_results, profile_override):
    os.environ["PROFILE"] = active_profile
    
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False
    
    if not profile_override:
        Container()._profiles = [active_profile]
    else:
        Container()._profiles = [profile_override]
    
    # Register bootstrap functions
    @bootstrap(profile)
    def service_one_bootstrap():
        bind("service_one", lambda: "Service One!", override=True)
    
    @bootstrap(active_profile)
    def service_two_bootstrap():
        bind("service_two", lambda: "Service Two!", override=True)

    for identifier, expected_result in zip(identifiers, expected_results):
        if expected_result is not None:
            result = Container()._resolve(identifier)
            assert result == expected_result
        else:
            with pytest.raises(ValueError, match=f"Service factory '{identifier}' not found"):
                Container()._resolve(identifier)

# Test Multiple Bootstraps Without Profile
@pytest.mark.parametrize(
    "profile,                  identifiers,                         services", [
    #----------------------------------------------------------------------------------------#
    (None,              ["service_one", "service_two"],     ["Service One!", "Service Two!"]),
    ("test_profile",    ["service_one", "service_two"],     ["Service One!", "Service Two!"]),
    ])
def test_forced_multi(profile, identifiers, services):
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False
    
    # Ensure no profile is set
    if not profile: # no profile
        os.environ.pop("PROFILE", None)  # Remove PROFILE from environment
        Container()._profiles = []  # Set the container"s profile to an empty string
    else: # not matched profile
        os.environ["PROFILE"] = profile  
        Container()._profiles = [profile]  

    # Register bootstrap functions
    @bootstrap()
    def service_one_bootstrap():
        bind("service_one", lambda: "Service One!", override=True)
    
    @bootstrap()
    def service_two_bootstrap():
        bind("service_two", lambda: "Service Two!", override=True)

    # Validate that services were registered and can be resolved
    for identifier, expected_service in zip(identifiers, services):
        result = Container()._resolve(identifier)
        assert result == expected_service

def test_bootstrap_immediate_execution():
    """Test that bootstrap functions with immediate=True are executed immediately."""
    # Clear any existing bindings
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False
    
    # Track function execution using a global state
    execution_tracker = {"immediate_executed": False, "non_immediate_executed": False}
    
    # Create test bootstrap functions with tracking
    @bootstrap(immediate=False)
    def non_immediate_bootstrap():
        execution_tracker["non_immediate_executed"] = True
        bind("delayed_service", lambda: "Not Immediately Available!")
    
    # Immediate bootstrap - should execute right away
    @bootstrap(immediate=True)
    def immediate_bootstrap():
        execution_tracker["immediate_executed"] = True
        bind("immediate_service", lambda: "Immediately Available!")
    
    # At this point, only the immediate bootstrap should have been executed
    assert execution_tracker["immediate_executed"] == True, "Immediate bootstrap function was not executed immediately"
    assert execution_tracker["non_immediate_executed"] == False, "Non-immediate bootstrap function was executed too early"
    
    # Verify immediate service is available without triggering non-immediate bootstraps
    assert "immediate_service" in container._service_factories
    
    # Mark container as already bootstrapped to prevent auto-bootstrap during resolve
    container._binded = True
    immediate_result = container._resolve("immediate_service")
    assert immediate_result == "Immediately Available!"
    
    # Verify non-immediate bootstrap still hasn't run
    assert execution_tracker["non_immediate_executed"] == False
    assert "delayed_service" not in container._service_factories
    
    # Now manually run non-immediate bootstrap 
    non_immediate_bootstrap()
    
    # Verify both services are available
    assert execution_tracker["non_immediate_executed"] == True
    assert "delayed_service" in container._service_factories
    
    delayed_result = container._resolve("delayed_service")
    assert delayed_result == "Not Immediately Available!"

# Test mock_env Decorator Functionality
@pytest.mark.parametrize(
    "active_profile",
    ["test_profile", "other_profile"],
)
def test_mock_env_functionality(active_profile, mock_env_flag):
    os.environ["PROFILE"] = active_profile

    @mock_env("MOCK_ENV", "1")
    def initialize():
        bind("mocked_service", lambda: "Mocked!", override=True)

    assert "MOCK" in Container().profiles
    assert Container()._resolve("mocked_service") == "Mocked!"


def test_mock_env_immediate_execution(mock_env_flag):
    """mock_env should execute immediately, similar to bootstrap(immediate=True)."""
    os.environ["PROFILE"] = "test_profile"

    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    execution_tracker = {"mock_env_executed": False, "bootstrap_executed": False}

    @bootstrap(immediate=False)
    def delayed_bootstrap():
        execution_tracker["bootstrap_executed"] = True
        bind("delayed_service", lambda: "Delayed Service!")

    @mock_env("MOCK_ENV", "1")
    def immediate_mock_env():
        execution_tracker["mock_env_executed"] = True
        bind("mock_service", lambda: "Mock Service!", override=True)

    assert execution_tracker["mock_env_executed"] is True
    assert execution_tracker["bootstrap_executed"] is False
    assert "mock_service" in container._service_factories
    assert "MOCK" in container.profiles

    container._binded = True
    assert container._resolve("mock_service") == "Mock Service!"
    assert execution_tracker["bootstrap_executed"] is False
    assert "delayed_service" not in container._service_factories


def test_mock_env_vs_bootstrap_immediate(mock_env_flag):
    """mock_env behaves like bootstrap(immediate=True)."""
    os.environ["PROFILE"] = "dev"

    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    execution_tracker = {"mock_env_executed": False, "bootstrap_immediate_executed": False}

    @mock_env("MOCK_ENV", "1")
    def mock_env_setup():
        execution_tracker["mock_env_executed"] = True
        bind("mock_service", lambda: "Mock Service!", override=True)

    @bootstrap(immediate=True)
    def bootstrap_immediate_setup():
        execution_tracker["bootstrap_immediate_executed"] = True
        bind("bootstrap_service", lambda: "Bootstrap Service!", override=True)

    assert execution_tracker["mock_env_executed"] is True
    assert execution_tracker["bootstrap_immediate_executed"] is True
    assert "mock_service" in container._service_factories
    assert "bootstrap_service" in container._service_factories

    container._binded = True
    assert container._resolve("mock_service") == "Mock Service!"
    assert container._resolve("bootstrap_service") == "Bootstrap Service!"


@pytest.mark.parametrize("active_profile", ["test_profile", "another_profile"])
def test_mock_env_multiple_functions(active_profile, mock_env_flag):
    os.environ["PROFILE"] = active_profile
    
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    @mock_env("MOCK_ENV", "1")
    def mock_one_setup():
        bind("mock_one", lambda: "Mock One!", override=True)

    @mock_env("MOCK_ENV", "1")
    def mock_two_setup():
        bind("mock_two", lambda: "Mock Two!", override=True)

    assert "MOCK" in Container().profiles
    assert Container()._resolve("mock_one") == "Mock One!"
    assert Container()._resolve("mock_two") == "Mock Two!"


def test_mock_env_without_existing_profile(mock_env_flag):
    os.environ["PROFILE"] = ""

    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False
    @mock_env("MOCK_ENV", "1")
    def mock_setup():
        bind("mock_service", lambda: "Mock Service!", override=True)

    assert Container().profiles == ["MOCK"]
    assert Container()._resolve("mock_service") == "Mock Service!"


def test_mock_env_with_injection(mock_env_flag):
    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    @mock_env("MOCK_ENV", "1")
    def setup_mock_services():
        bind("mock_dependency", lambda: Dependency(), override=True)
        bind("mock_service", lambda: Service(), override=True)

    @inject("mock_dependency")
    def test_function(dependency: Dependency):
        return dependency.greet()

    assert test_function() == "Hello from Dependency!"

    @inject("mock_service")
    class TestClass:
        def __init__(self, service: Service):
            self.service = service

        def get_service(self):
            return self.service

    test_instance = TestClass()
    assert isinstance(test_instance.service, Service)


# ✅ Works perfectly - executes immediately 
@mock_env("MOCK_ENV", "1")
def setup_test_services():
    bind("test_db", Service, singleton=True)
    bind("test_api", Dependency)

# ✅ Profile support works with automatic MOCK profile
@mock_env("MOCK_ENV", "1")
def setup_testing_mocks():
    bind("payment_service", DependencyA)


def test_mock_env_disabled_without_flag():
    original_profile = os.environ.get("PROFILE")
    os.environ["PROFILE"] = ""
    os.environ.pop("MOCK_ENV", None)

    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    marker = {"executed": False}

    @mock_env("MOCK_ENV", "1")
    def mock_setup():
        marker["executed"] = True
        bind("mock_service", lambda: "Mock Service!", override=True)

    assert marker["executed"] is False
    assert "MOCK" not in Container().profiles
    with pytest.raises(ValueError):
        Container()._resolve("mock_service")

    if original_profile is None:
        os.environ.pop("PROFILE", None)
    else:
        os.environ["PROFILE"] = original_profile


def test_mock_env_wrong_value(mock_env_flag):
    os.environ["MOCK_ENV"] = "0"

    Container.reset_instance()
    container = Container()
    container._service_factories.clear()
    container._singletons.clear()
    container._bootstraps.clear()
    container._binded = False

    marker = {"executed": False}

    @mock_env("MOCK_ENV", "1")
    def setup_wrong_value():
        marker["executed"] = True
        bind("wrong_value_service", lambda: "nope", override=True)

    assert marker["executed"] is False
    assert "wrong_value_service" not in container._service_factories
