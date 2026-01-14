# Default target
.DEFAULT_GOAL := help

# VENV_DIR based on location
VENV_DIR = ./.venv

# Python and pip
PYTHON = $(VENV_DIR)/bin/python
PIP = $(VENV_DIR)/bin/pip

# Help
help:
	@echo ""
	@echo "  Makefile for Python Package"
	@echo ""
	@echo "	 Usage:"
	@echo "  make install                  - Install production dependencies"
	@echo "  make dev                      - Install production and development dependencies"
	@echo "  make test                     - Run tests for the service"
	@echo "  make clean                    - Clean up build artifacts and .venv"
	@echo ""

# Create virtual environment if it doesn't exist
ensure-venv:
	@if [ ! -d "$(VENV_DIR)" ]; then \
		echo "Creating virtual environment at $(VENV_DIR)"; \
		python3 -m venv $(VENV_DIR); \
	fi
	@if [ ! -f "$(PIP)" ]; then \
		echo "Upgrading pip in virtual environment"; \
		$(VENV_DIR)/bin/python -m pip install --upgrade pip; \
	fi
	@echo "Upgrading pip to latest version..."
	@"$(PYTHON)" -m pip install --upgrade pip


# Install runtime dependencies
install: ensure-venv
	@echo "Installing dependencies from requirements.txt files..."

	@# First check root directory
	@if [ -f "requirements.txt" ]; then \
		echo ""; \
		echo "📦 Installing from ./requirements.txt"; \
		$(PIP) install -r requirements.txt; \
	fi

# Install development dependencies
install-dev: install
	@echo "Installing development dependencies..."

	@# First check root directory
	@if [ -f "requirements-dev.txt" ]; then \
		echo ""; \
		echo "📦 Installing from ./requirements-dev.txt"; \
		$(PIP) install -r requirements-dev.txt; \
	fi

# Run tests
test: install-dev
	@echo "Generating version badge..."
	@$(PYTHON) scripts/build.py
	@echo "Running tests..."
	@if [ -d "./tests" ]; then \
		echo "Running tests in ./tests"; \
		PYTHONPATH=$(CURDIR) $(PYTHON) -m pytest -s -x -ra --durations=10 -vv tests; \
	else \
		echo "Skipping project root — no tests/ directory found."; \
	fi

# Ensure dist directory exists
ensure-dist:
	@mkdir -p dist

# Clean up
clean:
	rm -rf $(VENV_DIR)
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete
	find . -type d -name '.pytest_cache' -delete
	find . -type d -name '*.egg-info' -delete