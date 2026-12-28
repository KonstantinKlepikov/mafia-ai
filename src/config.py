from pydantic_settings import BaseSettings, SettingsConfigDict


class MafiaSettings(BaseSettings):
    """Unified Mafia service settings - combines LLM and Game settings.

    Attrs:
        ollama_model: Name of the model to use for generation.
        ollama_base_url: Ollama HTTP endpoint.
        message_max_tokens: Max tokens for agent message generation.
        vote_max_tokens: Max tokens for vote generation.
        phase_utterance_limit: Number of successful messages in each phase.
        memory_summary_message_threshold: New messages before summarization.
        memory_recent_message_count: Unsummarized recent messages to retain.
        log_level: Loguru log level for application logging.
        log_to_file: Whether to write application logs to a rotating file.
        ui_enabled: Whether to enable Flet UI.
        ui_port: Port for Flet UI web server.

    """

    # LLM settings
    ollama_model: str = 'llama3.1:8b'
    ollama_base_url: str = 'http://localhost:11434'
    message_max_tokens: int = 150
    vote_max_tokens: int = 50
    phase_utterance_limit: int = 20
    memory_summary_message_threshold: int = 16
    memory_recent_message_count: int = 6
    log_level: str = 'INFO'
    log_to_file: bool = False

    # UI settings
    ui_enabled: bool = True
    ui_port: int = 8550

    model_config = SettingsConfigDict(env_prefix='', extra='ignore')


class AdminFletSettings(BaseSettings):
    """Settings for the Flet admin panel."""

    poll_interval_seconds: float = 0.1
    window_width: int = 1400
    window_height: int = 900

    model_config = SettingsConfigDict(env_prefix='', extra='ignore')
