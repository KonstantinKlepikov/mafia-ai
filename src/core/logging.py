import sys
from pathlib import Path

from loguru import logger

DEFAULT_LOG_FILE = Path(__file__).resolve().parents[1] / 'logs' / 'current.log'

LOG_FORMAT = (
    '<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | '
    '<level>{level: <8}</level> | '
    '<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - '
    '<level>{message}</level>'
)


def setup_logging(
    level: str = 'INFO',
    log_to_file: bool = False,
    log_file: str | Path = DEFAULT_LOG_FILE,
) -> None:
    """Инициализирует loguru для консоли и (опционально) файла."""
    logger.remove()

    logger.add(
        sys.stderr,
        level=level.upper(),
        format=LOG_FORMAT,
        colorize=True,
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )

    if log_to_file:
        log_file_path = Path(log_file)
        log_file_path.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            log_file_path,
            level=level.upper(),
            format=LOG_FORMAT,
            enqueue=True,
            rotation='10 MB',
            retention='14 days',
            compression='gz',
            backtrace=False,
            diagnose=False,
        )
