# Set the package index URL and optional credentials.
# You can override these from the CLI, environment, or include file:
#     make install INDEX_URL=... INDEX_URL_USERNAME=... INDEX_URL_TOKEN=...
#------------------------------------------------------
INDEX_URL ?= gch-sc.github.io/PyIndexServer/packages/

INDEX_URL_USERNAME ?= $(shell gh api user --jq .login 2>/dev/null || echo "")

INDEX_URL_TOKEN ?= $(shell gh auth token 2>/dev/null || echo "")

GIT_TOKEN ?= $(shell gh auth token 2>/dev/null || echo "")
#------------------------------------------------------