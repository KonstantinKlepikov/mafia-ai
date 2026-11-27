from typing import AsyncGenerator

import pytest
from ollama import AsyncClient

from config import AdminFletSettings, MafiaSettings


@pytest.fixture(scope='session')
def settings() -> MafiaSettings:
    """Override settings"""
    config_dict = {}  # type: ignore
    return MafiaSettings(**config_dict)  # type: ignore


@pytest.fixture(scope='session')
def ui_settings() -> AdminFletSettings:
    """Override settings"""
    config_dict = {}  # type: ignore
    return AdminFletSettings(**config_dict)  # type: ignore


@pytest.fixture(scope='function')
async def ollama_client() -> AsyncGenerator[AsyncClient, None]:
    """Llm"""
    yield AsyncClient()
