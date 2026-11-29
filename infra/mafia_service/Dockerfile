FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies and Ollama
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    netcat-traditional \
    ca-certificates \
    zstd \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama binary
RUN curl -fsSL https://ollama.ai/install.sh | sh

# Verify the Ollama executable without requiring a running server
RUN command -v ollama && test -x "$(command -v ollama)"

# Install the Poetry version that generated the lockfile
RUN pip install --no-cache-dir "poetry==2.1.2"

# Copy Poetry configuration
COPY pyproject.toml poetry.lock ./

# Install Python dependencies
RUN POETRY_VIRTUALENVS_CREATE=false poetry install --no-root --no-interaction

# Copy source code
COPY tests ./tests
COPY src ./src
COPY config ./config

ENV PYTHONPATH=/app/src

EXPOSE 8550

# Copy entrypoint script
COPY infra/mafia_service/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
