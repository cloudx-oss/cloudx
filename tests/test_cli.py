import pytest
import os
from unittest.mock import patch, mock_open, MagicMock, call
from typing import Dict, Any
from pathlib import Path
import cloudx

# Force cloudx submodule resolution to this workspace to avoid picking up an installed package
cloudx.__path__ = [str(Path(__file__).resolve().parents[1] / "cloudx")]

from cloudx.plugins import PluginLoader
from cloudx.cli import help_command, version_command
import cloudx.cli as cli_module

@pytest.mark.skip("Skipping cli init tests for now")
def test_init():
    orig_dir = os.getcwd()
    os.chdir("/temp")
    cli_module.init_command(project_name="test-project", services=["test-service"])
    os.chdir(orig_dir)

def test_help_command_execution(capsys):
    result = help_command()
    captured = capsys.readouterr()
    
    assert result is True
    assert "Usage:" in captured.out
    assert "Commands:" in captured.out
    assert "Command Options:" in captured.out
    assert "Examples:" in captured.out
    assert "init" in captured.out
    assert "add" in captured.out
    assert "--project" in captured.out
    assert "--services" in captured.out
    assert "--plugin" in captured.out

def test_version_command(capsys):
    with open("./VERSION", encoding="utf-8") as version_file:
        version = version_file.read().strip()
    result = version_command()
    captured = capsys.readouterr()
    
    assert result is True
    assert version in captured.out

@pytest.fixture
def mock_inputs():
    return {
        "project_name": "test-project",
        "microservice_name": "microservice-name",
        "project_folder": "",
        "project_description": "Test description"
    }

@pytest.fixture
def mock_plugin():
    plugin = MagicMock()
    plugin.name.return_value = "test-plugin"
    return plugin

@pytest.mark.parametrize(
    "plugin_name,       should_find", [
    #-------------------------------#
    ("test-plugin",         True),
    ("nonexistent-plugin",  False),
    ])
def test_find_plugin_by_name(plugin_name, should_find, mock_plugin):
    loader = PluginLoader()
    # Mock the finder to return plugins
    if should_find:
        loader.finder._plugins_by_type["boilerplate"] = [mock_plugin]
    else:
        loader.finder._plugins_by_type["boilerplate"] = []
    
    result = loader.find_plugin_by_name(plugin_name)
    
    if should_find:
        assert result == mock_plugin
    else:
        assert result is None

@pytest.mark.parametrize(
    "interface,             has_interface,      expected", [
    #----------------------------------------------------#
    ("generate_boilerplate",    True,            True),
    ("generate_boilerplate",    False,           False),
    (None,                      True,            True),
    ])
def test_is_valid_plugin(interface, has_interface, expected):
    from cloudx.plugins import BoilerplatePlugin
    
    loader = PluginLoader()
    
    # Create a mock plugin that inherits from BoilerplatePlugin
    class MockPlugin(BoilerplatePlugin):
        def name(self):
            return "test-plugin"
        
        def set_project(self, *args, **kwargs):
            pass
        
        def set_service(self, *args, **kwargs):
            pass
        
        def update_project(self, *args, **kwargs):
            pass
    
    # Create instance and set up interface method if needed
    mock_plugin = MockPlugin()
    
    # Only set up the interface method if has_interface is True
    if has_interface and interface:
        setattr(mock_plugin, interface, MagicMock())
    # For the False case, ensure the interface method doesn"t exist
    elif interface and not has_interface:
        if hasattr(mock_plugin, interface):
            delattr(mock_plugin, interface)
    
    result = loader.finder._is_valid_plugin(mock_plugin, "boilerplate", interface)
    assert result == expected

# Test plugin loader with multiple plugins
def test_plugin_loader_multiple_plugins():
    loader = PluginLoader()
    
    # Create multiple mock plugins
    plugin1 = MagicMock()
    plugin1.name.return_value = "plugin1"
    plugin2 = MagicMock()
    plugin2.name.return_value = "plugin2"
    
    loader.finder._plugins_by_type["boilerplate"] = [plugin1, plugin2]
    
    # Test finding each plugin
    assert loader.find_plugin_by_name("plugin1") == plugin1
    assert loader.find_plugin_by_name("plugin2") == plugin2

# Test plugin loader with invalid plugin format
def test_plugin_loader_invalid_plugin():
    loader = PluginLoader()
    invalid_plugin = object()  # Create a plain object without any methods
    
    result = loader.finder._is_valid_plugin(invalid_plugin, "boilerplate", None)
    assert result is False

def test_plugin_loader_duplicate_plugins():
    """Test handling of duplicate plugins"""
    loader = PluginLoader()
    
    plugin1 = MagicMock()
    plugin1.name.return_value = "same-name"
    plugin2 = MagicMock()
    plugin2.name.return_value = "same-name"
    
    loader.finder._plugins_by_type["boilerplate"] = [plugin1, plugin2]
    result = loader.find_plugin_by_name("same-name")
    assert result == plugin1  # Should return first matching plugin

@pytest.mark.parametrize(
    "plugin_interface,      has_interface,  expected_valid", [
    #----------------------------------------------------#
    ("generate_boilerplate",    True,           True),      # Has both name and required interface
    ("generate_boilerplate",    False,          False),     # Has name but missing required interface
    (None,                      True,           True),      # Only name is required when interface is None
    ])
def test_plugin_loader_interface_validation(plugin_interface, has_interface, expected_valid):
    """Test plugin interface validation with different interfaces"""
    from cloudx.plugins import BoilerplatePlugin
    
    loader = PluginLoader()
    
    # Create a mock plugin that inherits from BoilerplatePlugin
    class MockPlugin(BoilerplatePlugin):
        def name(self):
            return "test-plugin"
        
        def set_project(self, *args, **kwargs):
            pass
        
        def set_service(self, *args, **kwargs):
            pass
        
        def update_project(self, *args, **kwargs):
            pass
    
    plugin = MockPlugin()
    
    if has_interface and plugin_interface:
        setattr(plugin, plugin_interface, MagicMock())
    elif not has_interface and plugin_interface:
        # Ensure the interface method doesn"t exist
        if hasattr(plugin, plugin_interface):
            delattr(plugin, plugin_interface)
    
    result = loader.finder._is_valid_plugin(plugin, "boilerplate", plugin_interface)
    assert result is expected_valid


def test_init_command_with_plugin_creates_artifact(monkeypatch, tmp_path):
    call_order = []

    class FakePlugin:
        def name(self):
            return "demo-plugin"
        
        def set_service(self, service):
            call_order.append(("set_service", service))
            return True
        
        def set_project(self, project_name):
            call_order.append(("set_project", project_name))
            return True
        
        def update_project(self, service):
            call_order.append(("update_project", service))
            return True

    class FakeLoader:
        def __init__(self):
            call_order.append("loader-init")

        def load_plugin(self, plugin_type, plugin_name, interface=None):
            if plugin_name == "demo-plugin":
                return FakePlugin()
            return None

    monkeypatch.setattr(cli_module, "PluginLoader", FakeLoader)
    monkeypatch.chdir(tmp_path)

    result = cli_module.init_command(
        project_name="test-project",
        services=["test-service"],
        plugin_name="demo-plugin"
    )

    assert result is True
    assert call_order[0] == "loader-init"
    assert ("set_project", "test-project") in call_order
    assert ("set_service", "test-service") in call_order
    assert ("update_project", "test-service") in call_order
    # Verify set_project is called before set_service
    set_project_idx = call_order.index(("set_project", "test-project"))
    set_service_idx = call_order.index(("set_service", "test-service"))
    assert set_project_idx < set_service_idx
    # Verify update_project is called after set_service
    update_project_idx = call_order.index(("update_project", "test-service"))
    assert set_service_idx < update_project_idx


def test_add_command_with_plugin_creates_artifact(monkeypatch, tmp_path):
    call_order = []

    class FakePlugin:
        def name(self):
            return "demo-plugin"
        
        def set_service(self, service):
            call_order.append(("set_service", service))
            return True
        
        def update_project(self, service):
            call_order.append(("update_project", service))
            return True

    class FakeLoader:
        def __init__(self):
            call_order.append("loader-add")

        def load_plugin(self, plugin_type, plugin_name, interface=None):
            if plugin_name == "demo-plugin":
                return FakePlugin()
            return None

    monkeypatch.setattr(cli_module, "PluginLoader", FakeLoader)
    monkeypatch.chdir(tmp_path)

    result = cli_module.add_command(
        services=["test-service"],
        plugin_name="demo-plugin"
    )

    assert result is True
    assert call_order[0] == "loader-add"
    assert ("set_service", "test-service") in call_order
    assert ("update_project", "test-service") in call_order
    # Verify set_service is called before update_project
    set_service_idx = call_order.index(("set_service", "test-service"))
    update_project_idx = call_order.index(("update_project", "test-service"))
    assert set_service_idx < update_project_idx
