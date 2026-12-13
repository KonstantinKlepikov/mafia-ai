from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from config import MafiaSettings
from schemas import (
    Agent,
    AgentMemory,
    Audience,
    GameEvent,
    MemoryUpdate,
    Role,
)


class MemoryLogic:
    """Maintain a subjective summary and recent context for one agent."""

    def __init__(
        self,
        model: BaseChatModel,
        settings: MafiaSettings,
        agent: Agent,
    ) -> None:
        self.model = model
        self.settings = settings
        self._agent = agent

    def _visible_events(self, events: list[GameEvent]) -> list[GameEvent]:
        """Return only events the agent is allowed to observe."""
        return [
            event
            for event in events
            if event.audience is Audience.ALL
            or (
                event.audience is Audience.MAFIA_ONLY and self._agent.role is Role.MAFIA
            )
        ]

    @staticmethod
    def _format_events(events: list[GameEvent]) -> str:
        """Render journal events for prompts and summarization."""
        return '\n'.join(f'{event.source.name}: {event.content}' for event in events)

    async def prepare(
        self,
        memory: AgentMemory,
        events: list[GameEvent],
    ) -> AgentMemory:
        """Summarize old visible events and retain an unsummarized recent tail.

        Args:
            memory (AgentMemory): memory object
            events (list[GameEvent]): events

        Returns:
            AgentMemory: updated memory
        """
        # >>> decompose
        available = self._visible_events(events=events)
        pending = [
            event for event in available if event.id > memory.last_summarized_event_id
        ]
        recent_count = max(1, self.settings.memory_recent_message_count)

        if len(pending) <= self.settings.memory_summary_message_threshold:
            memory.visible_tail = [event.id for event in pending]
            return memory

        to_summarize = pending[:-recent_count]
        if not to_summarize:
            return memory
        # <<<

        previous = f'Previous memory:\n{memory.summary}."\n\n' if memory.summary else ''
        prompt = (
            'You maintain the private memory of a player '
            f'{self._agent.name.name}.\n'
            f'Role: {self._agent.role.value}\n'
            f'{previous}'
            'New events visible to this player:\n'
            f'{self._format_events(to_summarize)}\n\n'
            'Update the memory subjectively from this player perspective. '
            'Separate facts from suspicions and never include unseen events.'
        )
        structured_model = self.model.with_structured_output(MemoryUpdate)
        update = await structured_model.ainvoke(
            [
                SystemMessage(
                    content='Return a concise, faithful structured memory update.'
                ),
                HumanMessage(content=prompt),
            ]
        )
        if not isinstance(update, MemoryUpdate):
            raise TypeError('The memory summarizer returned an invalid result')

        memory.summary = update.summary
        memory.beliefs = update.beliefs
        memory.suspicions = update.suspicions
        memory.last_summarized_event_id = to_summarize[-1].id
        memory.visible_tail = [event.id for event in available[-recent_count:]]
        return memory

    def recent_events(
        self,
        memory: AgentMemory,
        events: list[GameEvent],
    ) -> list[GameEvent]:
        """Return the unsummarized visible tail after memory preparation."""
        tail_ids = set(memory.visible_tail)
        return [
            event
            for event in self._visible_events(events=events)
            if event.id in tail_ids
        ]
