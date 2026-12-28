import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from typing import Any

from _pytest.monkeypatch import MonkeyPatch

module_spec = spec_from_file_location(
    'logging_config',
    Path(__file__).parents[2] / 'src' / 'core' / 'logging.py',
)
assert module_spec is not None
assert module_spec.loader is not None
logging_config = module_from_spec(module_spec)
module_spec.loader.exec_module(logging_config)


class TestSetupLogging:
    """Test console and optional file logging configuration."""

    def test_setup_logging_when_file_disabled_adds_only_console(
        self,
        monkeypatch: MonkeyPatch,
    ) -> None:
        """Test file logging is disabled by default."""
        calls: list[tuple[object, dict[str, Any]]] = []
        monkeypatch.setattr(logging_config.logger, 'remove', lambda: None)
        monkeypatch.setattr(
            logging_config.logger,
            'add',
            lambda sink, **kwargs: calls.append((sink, kwargs)),
        )

        logging_config.setup_logging()

        assert len(calls) == 1
        assert calls[0][0] is sys.stderr

    def test_setup_logging_when_file_enabled_rotates_at_fifty_mb(
        self,
        monkeypatch: MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """Test enabling file logging configures the rotating sink."""
        calls: list[tuple[object, dict[str, Any]]] = []
        log_file = tmp_path / 'logs' / 'current.log'
        monkeypatch.setattr(logging_config.logger, 'remove', lambda: None)
        monkeypatch.setattr(
            logging_config.logger,
            'add',
            lambda sink, **kwargs: calls.append((sink, kwargs)),
        )

        logging_config.setup_logging(log_to_file=True, log_file=log_file)

        assert calls[1][0] == log_file
        assert calls[1][1]['rotation'] == '50 MB'
        assert log_file.parent.is_dir()
