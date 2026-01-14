# Contributing to cloudx

Thank you for your interest in contributing to cloudx! This document provides guidelines for contributing to the project.

## How to Report Bugs

If you find a bug, please open an issue on GitHub with:
- A clear, descriptive title
- Steps to reproduce the issue
- Expected behavior vs. actual behavior
- Python version and operating system
- Minimal code example that demonstrates the issue

## How to Suggest Features

We welcome feature suggestions! Please open an issue with:
- A clear description of the feature
- The problem it solves or use case it enables
- Example usage (code or pseudocode)

## Development Setup

1. Fork and clone the repository:
```bash
git clone https://github.com/cloudx-oss/cloudx.git
cd cloudx
```

2. Create a virtual environment and install dependencies:
```bash
make install-dev
```

3. Run tests to verify setup:
```bash
make test
```

## Code Style

cloudx follows these conventions:
- **PEP 8** style guide
- **Type hints** for all function parameters and return types
- **Google-style docstrings** for public functions and classes
- **Maximum line length**: 120 characters
- **Naming**: snake_case for functions/variables, PascalCase for classes

For detailed guidelines, see the "Code Style & Conventions" section in the README.

## Pull Request Process

1. Create a feature branch from `main`:
```bash
git checkout -b feature/your-feature-name
```

2. Make your changes and add tests for new functionality

3. Ensure all tests pass:
```bash
make test
```

4. Commit your changes with clear, descriptive messages

5. Push to your fork and open a pull request

6. Describe your changes in the PR description:
   - What problem does it solve?
   - What changes were made?
   - Are there any breaking changes?

## Testing Guidelines

- Write tests for all new functionality
- Follow the Arrange-Act-Assert pattern
- Place tests in the `tests/` directory
- Test file names: `test_<module_name>.py`
- Test function names: `test_<what_is_being_tested>`

## Questions?

If you have questions about contributing, feel free to open an issue for discussion.

## License

By contributing to cloudx, you agree that your contributions will be licensed under the MIT License.
