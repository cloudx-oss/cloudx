import pytest
import json
from typing import Optional, List, get_origin, get_args
from cloudx.utils import BaseModel


class Address(BaseModel):
    city: str
    country: str


class User(BaseModel):
    name: str
    age: Optional[int] = None
    address: Optional[Address] = None
    tags: Optional[List[str]] = None


class Project(BaseModel):
    title: str
    owner: User
    contributors: Optional[List[User]] = None


@pytest.mark.parametrize("model_class, input_data, expected_dict", [
    # Simple model with basic types
    (
        User,
        {"name": "Alice"},
        {"name": "Alice", "age": None, "address": None, "tags": None}
    ),
    # With all fields populated
    (
        User,
        {"name": "Bob", "age": 30, "tags": ["developer", "python"]},
        {"name": "Bob", "age": 30, "address": None, "tags": ["developer", "python"]}
    ),
    # With nested model
    (
        User,
        {"name": "Charlie", "address": {"city": "Kraków", "country": "Poland"}},
        {"name": "Charlie", "age": None, "address": {"city": "Kraków", "country": "Poland"}, "tags": None}
    ),
    # With deeply nested models
    (
        Project,
        {
            "title": "Web App",
            "owner": {
                "name": "Diana",
                "address": {"city": "Berlin", "country": "Germany"}
            },
            "contributors": [
                {"name": "Eve"},
                {"name": "Frank", "age": 25}
            ]
        },
        {
            "title": "Web App",
            "owner": {
                "name": "Diana",
                "age": None,
                "address": {"city": "Berlin", "country": "Germany"},
                "tags": None
            },
            "contributors": [
                {"name": "Eve", "age": None, "address": None, "tags": None},
                {"name": "Frank", "age": 25, "address": None, "tags": None}
            ]
        }
    ),
])
def test_model_serialization(model_class, input_data, expected_dict):
    # Test from_dict
    instance = model_class.from_dict(input_data)
    
    # Test to_dict
    result_dict = instance.to_dict()
    assert result_dict == expected_dict
    
    # Test to_json and back
    json_str = instance.to_json()
    dict_from_json = json.loads(json_str)
    assert dict_from_json == expected_dict


@pytest.mark.parametrize("field_type, input_value, expected", [
    (str, "hello", "hello"),
    (int, 42, 42),
    (int, "42", 42),
])
def test_basic_type_conversion(field_type, input_value, expected):
    class TestModel(BaseModel):
        value: field_type
    
    instance = TestModel(value=input_value)
    assert instance.value == expected


def test_optional_type_handling():
    class TestModel(BaseModel):
        value: Optional[int] = None
    
    # Test with None
    instance1 = TestModel()
    assert instance1.value is None
    
    # Test with value
    instance2 = TestModel(value=42)
    assert instance2.value == 42


@pytest.mark.parametrize("invalid_input, field_type", [
    ("not_an_int", int),
    ("not_a_float", float),
])
def test_type_validation_error(invalid_input, field_type):
    class TestModel(BaseModel):
        value: field_type
    
    with pytest.raises(ValueError):
        TestModel(value=invalid_input)


@pytest.mark.parametrize("input_data, expected_city, expected_country", [
    (
        {
            "name": "Alice",
            "address": {"city": "Kraków", "country": "Poland"}
        },
        "Kraków",
        "Poland"
    ),
    (
        {
            "name": "Bob",
            "address": {"city": "London", "country": "UK"}
        },
        "London",
        "UK"
    ),
])
def test_nested_model_validation(input_data, expected_city, expected_country):
    user = User.from_dict(input_data)
    
    assert isinstance(user.address, Address)
    assert user.address.city == expected_city
    assert user.address.country == expected_country
    
    # Test conversion back to dict
    user_dict = user.to_dict()
    assert user_dict["address"]["city"] == expected_city
    assert user_dict["address"]["country"] == expected_country


@pytest.mark.parametrize("project_data, expected_contributors_count, expected_city", [
    (
        {
            "title": "API",
            "owner": {"name": "John"},
            "contributors": [
                {"name": "Alice", "age": 25},
                {"name": "Bob", "address": {"city": "London", "country": "UK"}}
            ]
        },
        2,
        "London"
    ),
    (
        {
            "title": "Mobile App",
            "owner": {"name": "Sarah"},
            "contributors": [
                {"name": "Tom", "address": {"city": "Paris", "country": "France"}}
            ]
        },
        1,
        "Paris"
    ),
])
def test_list_of_models(project_data, expected_contributors_count, expected_city):
    project = Project.from_dict(project_data)
    
    assert len(project.contributors) == expected_contributors_count
    
    # Check the city in the appropriate contributor based on test case
    if expected_contributors_count > 1 and expected_city == "London":
        address = project.contributors[1].address
    else:
        address = project.contributors[0].address
        
    assert address.city == expected_city


def test_direct_initialization():
    # Test direct initialization of simple model
    user1 = User(name="Direct", age=40)
    assert user1.name == "Direct"
    assert user1.age == 40
    
    # Test direct initialization with nested model
    address = Address(city="Tokyo", country="Japan")
    user2 = User(name="WithAddress", address=address)
    assert user2.name == "WithAddress"
    assert user2.address.city == "Tokyo"
    assert user2.address.country == "Japan"
    
    # Test conversion to dict
    user2_dict = user2.to_dict()
    assert user2_dict["address"]["city"] == "Tokyo"
    assert user2_dict["address"]["country"] == "Japan" 