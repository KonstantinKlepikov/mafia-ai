from functools import cached_property

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from langgraph.graph.state import CompiledStateGraph
from loguru import logger
from ollama import AsyncClient

from config import MafiaSettings
from schemas import (
    MEMORY_PATH,
    Agent,
    AgentName,
    Audience,
    GameEvent,
    Message,
    MessageType,
    Role,
    VoteEvent,
    VotingError,
)

from .memory import MemoryLogic
from .shared import Shared


class AgentLogic:
    """LangChain interaction and private memory for a single AI player."""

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
        self.shared = shared
        self._conversation_agent: CompiledStateGraph | None = None
        self._voting_agent: CompiledStateGraph | None = None

    @cached_property
    def model(self) -> ChatOllama:
        """Return the LangChain model used by this player's graphs."""
        return ChatOllama(
            model=self.settings.ollama_model,
            base_url=self.settings.ollama_base_url,
            num_predict=self.settings.message_max_tokens,
        )

    @cached_property
    def memory_logic(self) -> MemoryLogic:
        """Return the personal memory logic for this player."""
        return MemoryLogic(
            model=self.model,
            settings=self.settings,
            agent=self.agent,
        )

    @cached_property
    def _system_prompt(self) -> str:
        """Build the agent prompt from available base, role and persona files.

        TODO: test me

        """
        parts = [
            self._read_prompt('BASE.md'),
            f'Your player name is {self.agent.name.name}. ',
            self._read_prompt(f'{self.agent.role.value}.md'),
            self._read_prompt(f'{self.agent.name.value}.md'),
        ]
        return '\n\n'.join(part for part in parts if part)

    @property
    def conversation_agent(self) -> CompiledStateGraph:
        """Return the conversation graph for this player.

        TODO: test me

        """
        if self._conversation_agent is None:
            self._conversation_agent = create_agent(
                model=self.model,
                name=f'conversation-{self.agent.name.name}',
                tools=[],
                system_prompt=self._system_prompt,
            )
            logger.info(
                f'Created conversation agent {self.agent.name.name} '
                f'with model {self.settings.ollama_model}'
            )
        return self._conversation_agent

    @property
    def voting_agent(self) -> CompiledStateGraph:
        """Return the voting graph for this player."""
        if self._voting_agent is None:
            self._voting_agent = create_agent(
                model=ChatOllama(
                    model=self.settings.ollama_model,
                    base_url=self.settings.ollama_base_url,
                    num_predict=self.settings.vote_max_tokens,
                ),
                name=f'vote-{self.agent.name.name}',
                tools=[],
                system_prompt=self._system_prompt,
            )
            logger.info(f'Created voting agent for {self.agent.name.name}')
        return self._voting_agent

    def _read_prompt(self, filename: str, fallback: str = '') -> str:
        """Read prompt from .md file or return default fallback

        Args:
            filename (str): filename for reading
            fallback (str): default text. Default to ''.

        Returns:
            str: prompt text

        TODO: test me
        """
        path = MEMORY_PATH / filename
        if path.is_file():
            content = path.read_text().strip()
            if content:
                return content
        logger.debug(
            f'Empty prompt for {self.agent.name.name} and {filename=}. '
            f'Default prompt: {fallback}'
        )
        return fallback

    async def _context_messages(
        self,
        action: str,
    ) -> list[SystemMessage | HumanMessage | AIMessage]:
        # memory = self.shared.memories.setdefault(
        #     self.agent.name,
        #     AgentMemory(),
        # )
        memory = await self.memory_logic.prepare(
            memory=self.shared.memories[self.agent],
            events=self.shared.events,
        )
        messages: list[SystemMessage | HumanMessage | AIMessage] = []
        if memory.summary:
            messages.append(
                SystemMessage(content=f'Your private memory:\n{memory.summary}')
            )
        for event in self.memory_logic.recent_events(
            memory=memory,
            events=self.shared.events,
        ):
            messages.append(self._event_message(event))
        messages.append(HumanMessage(content=action))
        return messages

    def _event_message(self, event: GameEvent) -> HumanMessage | AIMessage:
        content = f'{event.source.name}: {event.content}'
        if event.source is self.agent.name:
            return AIMessage(content=content)
        return HumanMessage(content=content)

    @staticmethod
    def _message_content(message: AIMessage) -> str:
        if isinstance(message.content, str):
            return message.content.strip()
        blocks = [
            block.get('text', '')
            for block in message.content
            if isinstance(block, dict)
        ]
        return ''.join(blocks).strip()

    def _interlocutors(self, audience: Audience) -> str:
        """Interlocutoes for conversation

        Args:
            audience (Audience): target audience

        Returns:
            str: prompt

        TODO: test me

        """

        alive = ','.join(n.name.name for n in self.shared.alive)
        dead = ','.join(n.name.name for n in self.shared.eliminated)
        players = f'## Players\n\nAlive: {alive}\nDead: {dead}'

        if audience is Audience.MAFIA_ONLY:
            alive = ','.join(
                n.name.name for n in self.shared.mafia if n in self.shared.alive
            )
            players = players + f'\n\n## Alive mafia players\n\nAlive: {alive}'

        return players

    @staticmethod
    def _phase_instruction(audience: Audience) -> str:
        if audience is Audience.MAFIA_ONLY:
            return (
                'Night discussion with Mafia only. Agree on a likely victim. '
                'Make one short in-character contribution.'
            )
        return (
            'Public day discussion. React to the visible history and make one '
            'short in-character contribution.'
        )

    async def _invoke(
        self,
        graph: CompiledStateGraph,
        messages: list[SystemMessage | HumanMessage | AIMessage],
    ) -> str:
        result = await graph.ainvoke({'messages': messages})
        output_messages = result.get('messages', [])
        if not output_messages:
            raise RuntimeError('LangChain agent returned no messages')
        message = output_messages[-1]
        if not isinstance(message, AIMessage):
            raise TypeError('LangChain agent did not return an AIMessage')
        content = self._message_content(message)
        if not content:
            raise RuntimeError('LangChain agent returned an empty message')
        return content

    async def generate_message(self, audience: Audience) -> Message:
        """Generate one visible utterance from the player's personal context."""
        content = await self._invoke(
            graph=self.conversation_agent,
            messages=await self._context_messages(
                action=self._phase_instruction(audience)
            ),
        )
        return Message(
            type=MessageType.MESSAGE,
            source=self.agent.name,
            content=content,
            audience=audience,
        )

    async def generate_vote(self, audience: Audience) -> VoteEvent:
        """Generate and validate a vote against a living player."""
        eligible = (
            [agent for agent in self.shared.alive if agent.role is Role.CITIZEN]
            if audience is Audience.MAFIA_ONLY
            else self.shared.alive
        )
        candidates = [agent.name for agent in eligible]
        if not candidates:
            raise VotingError('No valid vote candidates are alive')
        candidate_names = ', '.join(candidate.name for candidate in candidates)
        content = await self._invoke(
            graph=self.voting_agent,
            messages=await self._context_messages(
                action=(
                    'It is time to vote. Choose exactly one of these living '
                    f'players: {candidate_names}. Respond with only the name.'
                )
            ),
        )
        normalized = content.strip().strip('`"\' .,:;')
        try:
            target = AgentName[normalized]
        except KeyError as exc:
            raise VotingError(f'Invalid vote target: {content!r}') from exc
        if target not in candidates:
            raise VotingError(f'Vote target is not alive: {target.name}')
        return VoteEvent(
            source=self.agent.name,
            target=target,
            audience=audience,
        )

    async def answer_question(
        self,
        audience: Audience,
        question: str,
    ) -> Message:
        """Generate an in-character answer using the player's own memory."""
        content = await self._invoke(
            graph=self.conversation_agent,
            messages=await self._context_messages(
                action=f'The host asks: {question}\nAnswer concisely.'
            ),
        )
        return Message(
            type=MessageType.MESSAGE,
            source=self.agent.name,
            content=content,
            audience=audience,
        )
