from functools import cached_property

from langchain.agents import create_agent
from langgraph.graph.state import CompiledStateGraph
from loguru import logger
from ollama import AsyncClient

from config import MafiaSettings
from schemas import (
    MEMORY_PATH,
    Agent,
    AgentName,
    Audience,
    Message,
    MessageTask,
    MessageType,
    VoteEvent,
)

from .shared import Shared


class AgentLogic:
    """Logic for a single AI agent."""

    def __init__(
        self,
        agent: Agent,
        ollama: AsyncClient,
        settings: MafiaSettings,
        shared: Shared,
    ) -> None:
        self.settings = settings
        self.ollama = ollama
        self.agent = agent
        self.memory_path = MEMORY_PATH
        self.shared = shared
        self._conversation_agent: CompiledStateGraph | None = None
        self._voting_agent: CompiledStateGraph | None = None

    @cached_property
    def _system_prompt(self) -> str:
        """Make system prompt for agent

        TODO: test me

        """
        system = (self.memory_path / 'BASE.md').read_text()
        persona = (self.memory_path / f'{self.agent.name.value}.md').read_text()
        role = (
            self.memory_path / f'{self.agent, self.agent.role.value}.md'
        ).read_text()
        return '\n'.join([system, persona, role])

    @property
    def conversation_agent(self) -> CompiledStateGraph:
        """Make langachain agent

        TODO: test me

        """
        if self._conversation_agent is None:
            self._conversation_agent = create_agent(
                model=self.settings.ollama_model,
                name=self.agent.name.name,
                # tools=[],
                system_prompt=self._system_prompt,
                # skills=[],
                # middleware=[],
            )
            logger.info(
                f'Created conversation agent with model {self.settings.ollama_model}'
            )
        return self._conversation_agent

    @property
    def voting_agent(self) -> CompiledStateGraph:
        """Make langachain agent

        TODO: test me

        """
        if self._voting_agent is None:
            self._voting_agent = create_agent(
                model=self.settings.ollama_model,
                name=self.agent.name.name,
                # tools=[],
                system_prompt=self._system_prompt,
                # skills=[],
                # middleware=[],
            )
            logger.info(f'Created votingagent with model {self.settings.ollama_model}')
        return self._voting_agent

    def _make_messages_hystory(self) -> str:
        return ''

    async def generate_message(self, message_task: MessageTask) -> Message:
        """Generate a message

        TODO: build me, test me
        TODO: generate, based on role

        """
        return Message(
            type=MessageType.MESSAGE,
            source=self.agent.name,
            target=message_task.target,
            content='',
            audience=message_task.audience,
        )

    async def generate_vote(self, audience: Audience) -> VoteEvent:
        """Generate a vote for elimination.

        Returns:
            VoteEvent

        TODO: test me
        TODO: repeat call llm for vote

        """
        return VoteEvent(
            source=self.agent.name,
            target=AgentName.Mayjor,
            audience=audience,
        )

    async def answer_question(self, message_task: MessageTask) -> Message:
        """Generate answer to host question.

        Returns:
            Generated answer text.

        TODO: test me

        """
        return Message(
            type=MessageType.MESSAGE,
            source=self.agent.name,
            target=message_task.target,
            content='',
            audience=message_task.audience,
        )
