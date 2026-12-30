# Single-stage build
FROM python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0

# Install uv for dependency management
COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /uvx /bin/

# uv manages this image. Remove the base pip and its vendored setuptools.
RUN uv pip uninstall --system pip

# Patch OS packages to fix base-image CVEs
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

# Set uv environment variables
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_CACHE=1

# Set working directory
WORKDIR /app

# Copy project files
COPY . /app

# Install dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-dev --frozen

# Create non-root user
RUN groupadd --gid 1001 mcp && \
    useradd --uid 1001 --gid mcp --no-create-home --shell /sbin/nologin mcp && \
    chown -R mcp:mcp /app

USER 1001

# Run the MCP server app
CMD ["/app/.venv/bin/python", "/app/main.py"]
