from datetime import UTC, datetime
from typing import cast

from langchain_core.language_models.chat_models import BaseChatModel

from config import MafiaSettings
from core.memory import MemoryLogic, visible_events
from schemas import (
    Agent,
    AgentMemory,
    AgentName,
    Audience,
    GameEvent,
    GamePhase,
    MemoryUpdate,
    Role,
)


class _StructuredModel:
    def with_structured_output(self, schema: object) -> '_StructuredModel':
        return self

    async def ainvoke(self, messages: object) -> MemoryUpdate:
        return MemoryUpdate(
            summary='Subjective summary',
            beliefs=['Mafia is coordinating'],
            suspicions={AgentName.Fatman: 'changed position'},
        )


class TestMemoryLogic:
    """Test visibility and per-player memory projection."""

    @staticmethod
    def _event(event_id: int, audience: Audience) -> GameEvent:
        return GameEvent(
            id=event_id,
            round=1,
            phase=GamePhase.DAY,
            audience=audience,
            source=AgentName.Fatman,
            content=f'event-{event_id}',
            created_at=datetime.now(UTC),
        )

    def test_visible_events_hide_mafia_history_from_citizen(self) -> None:
        """Test citizen cannot observe private Mafia events."""
        citizen = Agent(name=AgentName.Martha, role=Role.CITIZEN)
        events = [
            self._event(1, Audience.ALL),
            self._event(2, Audience.MAFIA_ONLY),
        ]

        result = visible_events(events=events, agent=citizen)

        assert [event.id for event in result] == [1]

    def test_visible_events_expose_mafia_history_to_mafia(self) -> None:
        """Test Mafia can observe public and private events."""
        mafia = Agent(name=AgentName.Rampage, role=Role.MAFIA)
        events = [
            self._event(1, Audience.ALL),
            self._event(2, Audience.MAFIA_ONLY),
        ]

        result = visible_events(events=events, agent=mafia)

        assert [event.id for event in result] == [1, 2]

    async def test_prepare_updates_only_selected_agent_memory(self) -> None:
        """Test summarization preserves an agent-specific compact history."""
        agent = Agent(name=AgentName.Rampage, role=Role.MAFIA)
        memory = AgentMemory()
        untouched = AgentMemory(summary='another player')
        settings = MafiaSettings(
            memory_summary_message_threshold=2,
            memory_recent_message_count=1,
        )
        service = MemoryLogic(
            model=cast(BaseChatModel, _StructuredModel()),
            settings=settings,
        )
        events = [self._event(event_id, Audience.ALL) for event_id in range(1, 5)]

        result = await service.prepare(
            agent=agent,
            memory=memory,
            events=events,
        )

        assert result.summary == 'Subjective summary'
        assert result.last_summarized_event_id == 3
        assert result.visible_tail == [4]
        assert untouched.summary == 'another player'
