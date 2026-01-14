# syntax=docker/dockerfile:1.4

# Build stage
FROM python:3.11-slim AS builder

# Define ARGs
ARG DESCRIPTION=""
ARG APP_NAME=""
ARG PIP_EXTRA_INDEX_URL=""
ARG GIT_TOKEN=""

# Install build dependencies
RUN apt-get update && apt-get install -y curl git && rm -rf /var/lib/apt/lists/*

# Force git to use the token when accessing github.com
RUN git config --global url."https://${GIT_TOKEN}@github.com/".insteadOf "https://github.com/"

# Set working directory
WORKDIR /build

# Install pip
RUN pip install --upgrade pip

# Copy application code
COPY . .

# Copy each app's requirements to a separate directory to avoid name conflicts
RUN for dir in ./apps/*; do \
      if [ -d "$dir" ]; then \
        app_name=$(basename "$dir"); \
        mkdir -p "./app-requirements/$app_name"; \
        cp "$dir"/requirements*.txt "./app-requirements/$app_name/" 2>/dev/null || true; \
      fi \
    done

# Install dependencies from all requirement files with GitHub access
RUN for app_dir in ./app-requirements/*; do \
      if [ -d "$app_dir" ]; then \
        echo "Installing dependencies for $(basename "$app_dir")"; \
        for req_file in "$app_dir"/*.txt; do \
          if [ -f "$req_file" ]; then \
            if [ -n "$PIP_EXTRA_INDEX_URL" ]; then \
              echo "Installing with extra index: $PIP_EXTRA_INDEX_URL"; \
              pip install --no-cache-dir --extra-index-url "$PIP_EXTRA_INDEX_URL" -r "$req_file"; \
            else \
              echo "Installing without extra index"; \
              pip install --no-cache-dir -r "$req_file"; \
            fi; \
          fi; \
        done; \
      fi; \
    done && rm -rf ./app-requirements


# Runtime stage
FROM python:3.11-slim

# Define ARGs again (needed for each stage)
ARG DESCRIPTION=""
ARG APP_NAME=""

# Add metadata
LABEL description="${DESCRIPTION}"
LABEL app.name="${APP_NAME}"

# Create non-root user for security
RUN groupadd -r app && useradd -r -g app app

RUN python -c "import platform; print(platform.platform())"

# Install runtime dependencies only
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY --from=builder /build /app

# Set proper permissions
RUN chown -R app:app /app

# Switch to non-root user
USER app

EXPOSE 8000

# Set APP_NAME as environment variable
ENV APP_NAME=${APP_NAME}

# Open to mock AWS environment
ENV PROFILE=MOCK_AWS
# Open to enable health check using the APP_NAME variable
# HEALTHCHECK --interval=30s --timeout=10s --retries=3 CMD curl -f http://localhost:8000/${APP_NAME}/health || exit 1

# Use python -m to run uvicorn with the correct app reference
CMD ["uvicorn", "app:x", "--host", "0.0.0.0", "--port", "8000"]