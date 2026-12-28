# mafia-ai

AI-powered Mafia game with autonomous agents.

## 🚀 Build & Run

### Prerequisites

- Python 3.11+ (recommended: 3.14)
- Poetry for dependency management
- Docker & Docker Compose
- Ollama (for LLM inference)

### Setup

```bash
echo "3.14.0" > .python-version
poetry install --with dev --no-root
```

### Docker Services

```bash
make build
make up
make down
make check  # Runs pytest, mypy, ruff
```

## 🌐 Access Points

- **[Admin UI](http://localhost:38550)** — Flet web interface for game management

## 📊 Configuration

### Environment Variables

Key environment variables (see `infra/.env`):

```bash
# Ollama Settings
OLLAMA_MODEL=smollm2:135m
OLLAMA_BASE_URL=http://localhost:11434

# Game Settings
PHASE_DURATION_SECONDS=60
VOTE_TIMEOUT_SECONDS=30
PHASE_UTTERANCE_LIMIT=20
MEMORY_SUMMARY_MESSAGE_THRESHOLD=16
MEMORY_RECENT_MESSAGE_COUNT=6
MESSAGE_MAX_TOKENS=150
VOTE_MAX_TOKENS=50
LOG_LEVEL=INFO
LOG_TO_FILE=false
```

Set `LOG_TO_FILE=true` to additionally write logs to `src/logs/current.log`.
The file is rotated at 50 MB.

### Dialogue memory

The game runs speaking phases sequentially until `PHASE_UTTERANCE_LIMIT`
successful messages have been published. Every agent receives a role-filtered
projection of the append-only event history and owns a separate compact memory.
Public messages are visible to everyone, while `MAFIA_ONLY` messages are omitted
from citizen contexts. Old visible messages are summarized independently for
each player when its message threshold is exceeded; the latest messages remain
available as an unsummarized tail.

![alt text](image.png)

## 🔬 Research

Experimental code and design documents are in `research/`:
