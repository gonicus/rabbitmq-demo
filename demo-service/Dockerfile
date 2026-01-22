# 0.9.11-python3.14-alpine
FROM ghcr.io/astral-sh/uv@sha256:1e5df9b67c8dd8285b71ab938d8297a217c9842910cae72df8f19367bd5765ad AS builder

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY src ./src
RUN uv sync --frozen --no-editable

# alpine:3.22.2
FROM python@sha256:8373231e1e906ddfb457748bfc032c4c06ada8c759b7b62d9c73ec2a3c56e710

# Use the special alpine guest user 
USER guest

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH"
COPY --from=builder --chown=guest:users /app/.venv /app/.venv
