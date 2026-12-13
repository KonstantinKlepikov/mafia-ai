from typing import cast

from ollama import AsyncClient

from config import MafiaSettings
from core.agent import AgentLogic
from core.game import Game
from core.shared import Shared
from schemas import Agent, Audience, Message, MessageType


class _AgentLogic:
    def __init__(self, agent: Agent, shared: Shared) -> None:
        self.agent = agent
        self.shared = shared
        self.visible_event_counts: list[int] = []

    async def generate_message(self, audience: Audience) -> Message:
        self.visible_event_counts.append(len(self.shared.events))
        return Message(
            type=MessageType.MESSAGE,
            source=self.agent.name,
            content=f'utterance-{len(self.shared.events) + 1}',
            audience=audience,
        )


class TestGameDialogue:
    """Test bounded sequential dialogue orchestration."""

    async def test_run_speak_phase_publishes_each_message_before_next_turn(
        self,
    ) -> None:
        """Test each new turn sees all previously published utterances."""
        shared = Shared()
        shared.begin()
        settings = MafiaSettings(phase_utterance_limit=5)
        game = Game(
            settings=settings,
            shared=shared,
            ollama=AsyncClient(),
        )
        logics = [_AgentLogic(agent=agent, shared=shared) for agent in shared.shuffled]
        game.agents = {logic.agent: cast(AgentLogic, logic) for logic in logics}

        await game._run_speak_phase(audience=Audience.ALL)

        observed_counts = [
            count for logic in logics for count in logic.visible_event_counts
        ]
        assert len(shared.events) == 5
        assert sorted(observed_counts) == [0, 1, 2, 3, 4]
        assert len(shared.messages) == 5
