ROOT_DIR := $(dir $(lastword $(MAKEFILE_LIST)))
include $(ROOT_DIR)common.mk

# Default target
.DEFAULT_GOAL := help
VENV_DIR = $(ROOT_DIR)/.venv

# Python and pip
PYTHON = $(VENV_DIR)/bin/python
PIP = $(VENV_DIR)/bin/pip

# PIP_INDEX_URL
URL := $(strip $(INDEX_URL))
USERNAME := $(strip $(INDEX_URL_USERNAME))
TOKEN := $(strip $(INDEX_URL_TOKEN))

# APP_DIR and APP_NAME
APP_DIR := $(shell basename $(CURDIR))
APP_NAME := $(APP_DIR)

# PIP_EXTRA_INDEX_URL
ifeq ($(URL),)
  PIP_EXTRA_INDEX_URL :=
else ifneq ($(and $(USERNAME),$(TOKEN)),)
  PIP_EXTRA_INDEX_URL := https://$(USERNAME):$(TOKEN)@$(URL)
else ifneq ($(TOKEN),)
  PIP_EXTRA_INDEX_URL := https://$(TOKEN)@$(URL)
else
  PIP_EXTRA_INDEX_URL := https://$(URL)
endif

# Create/upgrade Python virtual environment
define create_venv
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
endef

# Function to run tests for an optional app name
# If no app is provided, iterate all apps under ./apps/* and aggregate summary
define run_tests
	@echo "Running unit tests..."
	@total_pass=0; total_time=0; total_tests=0; \
	app_name="$(1)"; \
	if [ -n "$$app_name" ]; then \
		dirs="$(CURDIR)/apps/$$app_name"; \
		if [ ! -d "$$dirs" ]; then \
			echo "No app directory found: $$dirs"; \
			exit 1; \
		fi; \
	else \
		dirs="$(shell find $(CURDIR)/apps -mindepth 1 -maxdepth 1 -type d)"; \
	fi; \
	for dir in $$dirs; do \
		if [ -d $$dir/tests ]; then \
			echo ""; \
			echo "Running tests in $$dir"; \
			out=$$(mktemp); \
			( cd $$dir && ../../$(PYTHON) -m pytest -s -x -ra --durations=10 -vv tests > "$$out" 2>&1 ); status=$$?; \
			cat "$$out"; \
			pass_count=$$(grep -Eo "[0-9]+ passed" $$out | tail -1 | awk '{print $$1+0}'); \
			pass_count=$${pass_count:-0}; \
			time_sum=$$(grep -Eo " in [0-9.]+s" $$out | tail -1 | awk '{print $$2}' | tr -d 's'); \
			collected_count=$$(grep -Eo "collected [0-9]+ item(s)?" $$out | tail -1 | awk '{print $$2+0}'); \
			collected_count=$${collected_count:-0}; \
			if [ $$status -ne 0 ]; then \
				printf "\n\033[31m======================================== %s/%s passed in %s s =========================================\033[0m\n" "$$pass_count" "$$collected_count" "$$time_sum"; \
				rm -f "$$out"; \
				exit 1; \
			fi; \
			total_pass=$$((total_pass+pass_count)); \
			total_tests=$$((total_tests+collected_count)); \
			total_time=$$(awk -v a="$$total_time" -v b="$$time_sum" 'BEGIN{printf "%.2f", a + b}'); \
			rm -f "$$out"; \
		else \
			echo "Skipping $$dir — no tests/ directory found."; \
		fi; \
	done; \
		printf "\n\033[32m======================================== %s/%s passed in %s s =========================================\033[0m\n" "$$total_pass" "$$total_tests" "$$total_time";
endef

# Install requirements for [app] or all apps
define install_requirements
	@if [ -z "$(1)" ]; then \
		echo "Installing requirements for all apps, Requirements File: $(2)"; \
	else \
		echo "Installing requirements for App Name: $(1), Requirements File: $(2)"; \
	fi
	@find $(ROOT_DIR) -type f -name $(2) | while read req_file; do \
		req_dir=$$(basename $$(dirname $$req_file)); \
		if [ "$$req_dir" = "$(1)" ] || [ -z "$(1)" ]; then \
			echo "📦 Installing from $$req_file"; \
			if [ -z "$(PIP_EXTRA_INDEX_URL)" ]; then \
				$(PIP) install -r "$$req_file"; \
			else \
				$(PIP) install --extra-index-url "$(PIP_EXTRA_INDEX_URL)" -r "$$req_file"; \
			fi; \
		fi; \
	done
endef

# Run app with uvicorn (root or apps/[app], optional port)
define run_debug
	@if [ -z "$(1)" ]; then \
		echo "Running from root directory..."; \
		app_dir=$(ROOT_DIR); \
		python_path=$(PYTHON); \
	else \
		app_dir=$(ROOT_DIR)/apps/$(1); \
		if [ ! -d $$app_dir ]; then \
			echo "No app directory found for app '$(1)'."; \
			exit 1; \
		fi; \
		python_path=../../$(PYTHON); \
	fi; \
	if [ -z "$(2)" ]; then \
		echo "Using free port: $(FREE_PORT)"; \
		cd $$app_dir && $(python_path) uvicorn app:x --reload --port $(FREE_PORT) --workers 4 --log-level debug; \
	else \
		echo "Using specified port: $(2)"; \
		cd $$app_dir && $(python_path) uvicorn app:x --reload --port $(2) --workers 4 --log-level debug; \
	fi
endef

# Build Docker image (docker|lambda) for [app] or root
define docker_build
	@if [ "$(2)" = "docker" ]; then \
		dockerfile_name="Dockerfile"; \
		suffix=""; \
	elif [ "$(2)" = "lambda" ]; then \
		dockerfile_name="Dockerfile.lambda"; \
		suffix="-lambda"; \
	else \
		echo "Invalid build type: $(2). Must be 'docker' or 'lambda'."; \
		exit 1; \
	fi; \
	\
	if [ -z "$(1)" ]; then \
		build_dir=$(ROOT_DIR); \
	else \
		build_dir=$(ROOT_DIR)/apps/$(1); \
		if [ ! -d $$build_dir ]; then \
			echo "No app directory found for app '$(1)'."; \
			exit 1; \
		fi; \
	fi; \
	\
	if [ ! -f $$build_dir/$$dockerfile_name ]; then \
		echo "Missing $$dockerfile_name in $$build_dir"; \
		exit 1; \
	fi; \
	\
	echo "Building Docker image from $$build_dir using $$dockerfile_name..."; \
	cd $$build_dir && tag_name=$$(basename $$(pwd))$$suffix && echo "Using tag: $$tag_name" && docker build \
		--build-arg PIP_EXTRA_INDEX_URL=$(PIP_EXTRA_INDEX_URL) \
		--build-arg GIT_TOKEN=$(GIT_TOKEN) \
		-f $$dockerfile_name \
		--no-cache \
		-t $$tag_name .
endef

# Run Docker container for [app] (docker|lambda, optional port)
define docker_run
	@docker_image_name="$(if $(1),$(1),$$(basename $$(pwd)))"; \
	if [ "$(3)" = "lambda" ]; then \
		docker_image_name="$$docker_image_name-lambda"; \
	fi; \
	\
	if [ -z "$(2)" ]; then \
		echo "Using free port: $(FREE_PORT)"; \
		port=$(FREE_PORT); \
	else \
		port=$(2); \
	fi; \
	\
	echo "Running container '$$docker_image_name' on port $$port..."; \
	docker rm -f "$$docker_image_name-container" 2>/dev/null || true; \
	docker run -d -p $$port:8000 --name "$$docker_image_name-container" "$$docker_image_name"; \
	echo "Container started. Access at http://localhost:$$port/$${docker_image_name%%-*}/health"
endef

# Show container logs for [app] (docker|lambda)
define docker_logs
	@container_name="$(if $(1),$(1),$$(basename $$(pwd)))"; \
	if [ "$(2)" = "lambda" ]; then \
		container_name="$$container_name-lambda"; \
	fi; \
	echo "Showing logs for container: $$container_name-container"; \
	docker logs "$$container_name-container"
endef

# Open interactive shell in image for [app] (docker|lambda)
define docker_debug
	@image_name="$(if $(1),$(1),$$(basename $$(pwd)))"; \
	if [ "$(2)" = "lambda" ]; then \
		image_name="$$image_name-lambda"; \
	fi; \
	echo "Opening interactive shell in image: $$image_name"; \
	docker run --rm -it --entrypoint /bin/bash "$$image_name"
endef

# Stop container for [app] (docker|lambda)
define docker_stop
	@container_name="$(if $(1),$(1),$$(basename $$(pwd)))"; \
	if [ "$(2)" = "lambda" ]; then \
		container_name="$$container_name-lambda"; \
	fi; \
	full_name="$$container_name-container"; \
	echo "Stopping container: $$full_name..."; \
	docker stop "$$full_name" 2>/dev/null || true
endef

# Remove container for [app] (docker|lambda)
define docker_rm
	@container_name="$(if $(1),$(1),$$(basename $$(pwd)))"; \
	if [ "$(2)" = "lambda" ]; then \
		container_name="$$container_name-lambda"; \
	fi; \
	full_name="$$container_name-container"; \
	echo "Removing container: $$full_name..."; \
	docker rm "$$full_name" 2>/dev/null || true
endef

# Stop/remove container and image for [app] (docker|lambda)
define docker_clean
	@image_name="$(if $(1),$(1),$$(basename $$(pwd)))"; \
	if [ "$(2)" = "lambda" ]; then \
		image_name="$$image_name-lambda"; \
	fi; \
	container_name="$$image_name-container"; \
	echo "Stopping container: $$container_name..."; \
	docker stop "$$container_name" 2>/dev/null || echo "Container not running"; \
	echo "Removing container: $$container_name..."; \
	docker rm "$$container_name" 2>/dev/null || echo "Container already removed"; \
	echo "Removing image: $$image_name..."; \
	docker rmi "$$image_name" --force 2>/dev/null || echo "Image already removed or not found"
endef

# Find free port (starting from 5000)
define find_free_port
$(shell for p in $$(seq 5000 6000); do \
    if ! lsof -i :$$p > /dev/null; then \
        echo $$p; \
        break; \
    fi; \
done)
endef

# FREE_PORT
FREE_PORT = $(find_free_port)

# Help
help:
	@echo ""
	@echo "  Makefile for Python Service"
	@echo "------------------------------------------------------------------------------------------------"
	@echo "  Usage:"
	@echo "  make install [app]                      - Install prod deps (all or specific app)"
	@echo "  make install-dev [app]                  - Install prod+dev deps (all or specific)"
	@echo "  make test [app]                         - Run tests (all apps or specific)"
	@echo "  make run [app] [port]                   - Run service (default free port)"
	@echo "  make help                               - Show this help message"
	@echo "  make clean                              - Clean .venv and Python caches"
	@echo "------------------------------------------------------------------------------------------------"
	@echo "  Docker Commands:"
	@echo "  make docker-build [app] [docker|lambda]           - Build Docker image"
	@echo "  make docker-run [app] [docker|lambda] [port]      - Run container (default free port)"
	@echo "  make docker-stop [app] [docker|lambda]            - Stop container"
	@echo "  make docker-rm [app] [docker|lambda]              - Remove container"
	@echo "  make docker-logs [app] [docker|lambda]            - View logs"
	@echo "  make docker-debug [app] [docker|lambda]           - Interactive shell"
	@echo "  make docker-clean [app] [docker|lambda]           - Stop/remove container and image"
	@echo "  make docker-clean-all                             - Remove all Docker caches/images"
	@echo "------------------------------------------------------------------------------------------------"


# Create virtual environment if it doesn't exist
ensure-venv:
	$(call create_venv)

# Install runtime dependencies
install: ensure-venv
	$(eval APP_NAME_TO_INSTALL=$(word 1,$(filter-out $@,$(MAKECMDGOALS))))
	$(call install_requirements,$(APP_NAME_TO_INSTALL),requirements.txt)

# Install development dependencies
install-dev: install
	$(eval APP_NAME_TO_INSTALL=$(word 1,$(filter-out $@,$(MAKECMDGOALS))))
	$(call install_requirements,$(APP_NAME_TO_INSTALL),requirements-dev.txt)

# Test target: optional app name
test:
	$(eval APP_NAME_TO_TEST=$(word 1,$(filter-out $@,$(MAKECMDGOALS))))
	$(call create_venv)
	$(call install_requirements,$(APP_NAME_TO_TEST),requirements.txt)
	$(call install_requirements,$(APP_NAME_TO_TEST),requirements-dev.txt)
	$(call run_tests,$(APP_NAME_TO_TEST))

# Run the service locally
run:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval APP_NAME_TO_RUN=$(word 1,$(ARGS)))
	$(eval PORT_TO_USE=$(word 2,$(ARGS)))
	$(call create_venv)
	$(call install_requirements,$(APP_NAME_TO_RUN),requirements.txt)
	$(call run_debug,$(APP_NAME_TO_RUN),$(PORT_TO_USE))

# Docker build
docker-build:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval FIRST_ARG=$(word 1,$(ARGS)))
	$(eval SECOND_ARG=$(word 2,$(ARGS)))
	$(if $(filter docker lambda,$(FIRST_ARG)), \
		$(eval APP_NAME_TO_BUILD=) \
		$(eval BUILD_TYPE=$(FIRST_ARG)), \
		$(eval APP_NAME_TO_BUILD=$(FIRST_ARG)) \
		$(eval BUILD_TYPE=$(if $(SECOND_ARG),$(SECOND_ARG),docker)) \
	)
	$(call docker_build,$(APP_NAME_TO_BUILD),$(BUILD_TYPE))

# Docker run with appropriate environment
docker-run:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval FIRST_ARG=$(word 1,$(ARGS)))
	$(eval SECOND_ARG=$(word 2,$(ARGS)))
	$(eval THIRD_ARG=$(word 3,$(ARGS)))

	# Detect build type from args (lambda/docker)
	$(if $(filter docker lambda,$(FIRST_ARG)), \
		$(eval APP_NAME_TO_RUN=) \
		$(eval PORT_TO_USE=) \
		$(eval RUN_TYPE=$(FIRST_ARG)), \
		$(if $(filter docker lambda,$(SECOND_ARG)), \
			$(eval APP_NAME_TO_RUN=$(FIRST_ARG)) \
			$(eval PORT_TO_USE=) \
			$(eval RUN_TYPE=$(SECOND_ARG)), \
			$(eval APP_NAME_TO_RUN=$(FIRST_ARG)) \
			$(eval PORT_TO_USE=$(SECOND_ARG)) \
			$(eval RUN_TYPE=$(if $(THIRD_ARG),$(THIRD_ARG),docker)) \
		) \
	)

	$(call docker_run,$(APP_NAME_TO_RUN),$(PORT_TO_USE),$(RUN_TYPE))
		
# View Docker container logs
docker-logs:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval FIRST_ARG=$(word 1,$(ARGS)))
	$(eval SECOND_ARG=$(word 2,$(ARGS)))

	$(if $(filter docker lambda,$(FIRST_ARG)), \
		$(eval APP_NAME_TO_LOG=) \
		$(eval LOG_TYPE=$(FIRST_ARG)), \
		$(eval APP_NAME_TO_LOG=$(FIRST_ARG)) \
		$(eval LOG_TYPE=$(if $(SECOND_ARG),$(SECOND_ARG),docker)) \
	)

	$(call docker_logs,$(APP_NAME_TO_LOG),$(LOG_TYPE))

# Run Docker container in interactive debug mode
docker-debug:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval FIRST_ARG=$(word 1,$(ARGS)))
	$(eval SECOND_ARG=$(word 2,$(ARGS)))

	$(if $(filter docker lambda,$(FIRST_ARG)), \
		$(eval APP_NAME_TO_DEBUG=) \
		$(eval DEBUG_TYPE=$(FIRST_ARG)), \
		$(eval APP_NAME_TO_DEBUG=$(FIRST_ARG)) \
		$(eval DEBUG_TYPE=$(if $(SECOND_ARG),$(SECOND_ARG),docker)) \
	)

	$(call docker_debug,$(APP_NAME_TO_DEBUG),$(DEBUG_TYPE))

docker-stop:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval FIRST_ARG=$(word 1,$(ARGS)))
	$(eval SECOND_ARG=$(word 2,$(ARGS)))

	$(if $(filter docker lambda,$(FIRST_ARG)), \
		$(eval APP_NAME_TO_STOP=) \
		$(eval STOP_TYPE=$(FIRST_ARG)), \
		$(eval APP_NAME_TO_STOP=$(FIRST_ARG)) \
		$(eval STOP_TYPE=$(if $(SECOND_ARG),$(SECOND_ARG),docker)) \
	)

	$(call docker_stop,$(APP_NAME_TO_STOP),$(STOP_TYPE))

docker-rm:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval FIRST_ARG=$(word 1,$(ARGS)))
	$(eval SECOND_ARG=$(word 2,$(ARGS)))

	$(if $(filter docker lambda,$(FIRST_ARG)), \
		$(eval APP_NAME_TO_RM=) \
		$(eval RM_TYPE=$(FIRST_ARG)), \
		$(eval APP_NAME_TO_RM=$(FIRST_ARG)) \
		$(eval RM_TYPE=$(if $(SECOND_ARG),$(SECOND_ARG),docker)) \
	)

	$(call docker_rm,$(APP_NAME_TO_RM),$(RM_TYPE))

docker-clean:
	$(eval ARGS=$(filter-out $@,$(MAKECMDGOALS)))
	$(eval FIRST_ARG=$(word 1,$(ARGS)))
	$(eval SECOND_ARG=$(word 2,$(ARGS)))

	$(if $(filter docker lambda,$(FIRST_ARG)), \
		$(eval APP_NAME_TO_CLEAN=) \
		$(eval CLEAN_TYPE=$(FIRST_ARG)), \
		$(eval APP_NAME_TO_CLEAN=$(FIRST_ARG)) \
		$(eval CLEAN_TYPE=$(if $(SECOND_ARG),$(SECOND_ARG),docker)) \
	)

	$(call docker_clean,$(APP_NAME_TO_CLEAN),$(CLEAN_TYPE))

# Clean all Docker cache and images
docker-clean-all:
	@echo "Stopping all containers..."
	-docker stop $(shell docker ps -aq)
	@echo "Removing all containers..."
	-docker rm $(shell docker ps -aq)
	@echo "Removing all images..."
	-docker rmi $(shell docker images -q) --force
	@echo "Removing build cache..."
	docker builder prune -af
	@echo "Removing volumes..."
	docker volume prune -f
	@echo "Removing networks..."
	docker network prune -f
	@echo "Cleaning system..."
	docker system prune -af
	@echo "All Docker cache and images removed."

# Clean up
clean:
	rm -rf $(VENV_DIR)
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete

# Remove the app name from the list of goals so it doesn't interfere with make
%:
	@:
