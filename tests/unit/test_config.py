from _pytest.monkeypatch import MonkeyPatch

from config import MafiaSettings


class TestMafiaSettings:
    """Test environment-backed Mafia settings."""

    def test_log_to_file_defaults_to_false(
        self,
        monkeypatch: MonkeyPatch,
    ) -> None:
        """Test file logging is disabled unless explicitly enabled."""
        monkeypatch.delenv('LOG_TO_FILE', raising=False)

        settings = MafiaSettings()

        assert settings.log_to_file is False

    def test_log_to_file_reads_environment(
        self,
        monkeypatch: MonkeyPatch,
    ) -> None:
        """Test the file logging flag can be enabled from the environment."""
        monkeypatch.setenv('LOG_TO_FILE', 'true')

        settings = MafiaSettings()

        assert settings.log_to_file is True
