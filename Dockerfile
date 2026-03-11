# ── Build stage ──────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy dependency files first (cache layer)
COPY pyproject.toml uv.lock ./

# Install dependencies (no dev, frozen lockfile)
RUN uv sync --frozen --no-dev --no-install-project

# Copy source code
COPY src/ src/
COPY README.md ./

# Install the project itself
RUN uv sync --frozen --no-dev

# ── Runtime stage ────────────────────────────────────────────────────
FROM python:3.12-slim

# Create non-root user
RUN groupadd -r botuser && useradd -r -g botuser -m botuser

WORKDIR /app

# Copy the virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy source code
COPY --from=builder /app/src /app/src

# Ensure data directory exists
RUN mkdir -p /app/data && chown -R botuser:botuser /app/data

# Copy uv for entry point
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Switch to non-root user
USER botuser

# Use the venv Python directly
ENV PATH="/app/.venv/bin:$PATH"

ENTRYPOINT ["python", "-m", "scorm_agents.bot.main"]
