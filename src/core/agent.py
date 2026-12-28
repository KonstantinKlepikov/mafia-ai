from functools import cached_property

from langchain.agents import create_agent
from langchain_core.messages import AIMessage
from langchain_ollama import ChatOllama
from langgraph.graph.state import CompiledStateGraph
from loguru import logger
from ollama import AsyncClient

from config import MafiaSettings
from schemas import (
    Agent,
    AgentName,
    Audience,
    Memory,
    Message,
    MessageType,
    VoteEvent,
    VotingError,
)
from utils import alwrapper, lwrapper

from .prompts import PromptMaker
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
        self.memory = Memory()
        self._conversation_agent: CompiledStateGraph | None = None
        self._voting_agent: CompiledStateGraph | None = None
        self._maker = PromptMaker(agent=agent, memory=self.memory, shared=shared)

    @cached_property
    @lwrapper(context='AgentLogic')
    def model(self) -> ChatOllama:
        """Return the LangChain model used by this player's graphs."""
        return ChatOllama(
            model=self.settings.ollama_model,
            base_url=self.settings.ollama_base_url,
            num_predict=self.settings.message_max_tokens,
            reasoning=False,
        )

    @property
    @lwrapper(context='AgentLogic')
    def conversation_agent(self) -> CompiledStateGraph:
        """Return the conversation graph for this player.

        TODO: test me

        """
        if self._conversation_agent is None:
            self._conversation_agent = create_agent(
                model=self.model,
                name=f'conversation-{self.agent.name.name}',
            )
            logger.info(
                f'Created conversation agent {self.agent.name.name} '
                f'with model {self.settings.ollama_model}'
            )
        return self._conversation_agent

    @property
    @lwrapper(context='AgentLogic')
    def voting_agent(self) -> CompiledStateGraph:
        """Return the voting graph for this player."""
        if self._voting_agent is None:
            self._voting_agent = create_agent(
                model=ChatOllama(
                    model=self.settings.ollama_model,
                    base_url=self.settings.ollama_base_url,
                    num_predict=self.settings.vote_max_tokens,
                    reasoning=False,
                ),
                name=f'vote-{self.agent.name.name}',
            )
            logger.info(f'Created voting agent for {self.agent.name.name}')
        return self._voting_agent

    @alwrapper(context='AgentLogic')
    async def _prepare_memory(self) -> None:
        """Summarize old visible events and retain an unsummarized recent tail."""
        logger.debug(f'Current memory of agent {self.agent.name.name}: {self.memory}')
        # >>> decompose
        available = self._maker.visible()
        pending = [msg for msg in available if msg.id > self.memory.last_summarized]
        recent_count = max(1, self.settings.memory_recent_message_count)

        if len(pending) <= self.settings.memory_summary_message_threshold:
            self.memory.visible_tail = [msg.id for msg in pending]
            return

        to_summarize = pending[:-recent_count]
        if not to_summarize:
            return
        # <<<

        prompt = self._maker.summary_prompt(
            memory=self.memory.summary,
            conversation=self._maker.format_msg(to_summarize),
        )
        logger.debug(f'Summary prompt of agent {self.agent.name.name}: {prompt}')
        update = await self.model.ainvoke(prompt)
        self.memory.summary = update.content
        self.memory.last_summarized = to_summarize[-1].id
        self.memory.visible_tail = [msg.id for msg in available[-recent_count:]]
        logger.debug(
            f'Modificated memory of agent {self.agent.name.name}: {self.memory}'
        )

    @staticmethod
    @lwrapper(context='AgentLogic')
    def _message_content(message: AIMessage) -> str:
        if isinstance(message.content, str):
            return message.content.strip()
        blocks = [
            block.get('text', '')
            for block in message.content
            if isinstance(block, dict)
        ]
        return ''.join(blocks).strip()

    @alwrapper(context='AgentLogic')
    async def _invoke(
        self,
        graph: CompiledStateGraph,
        prompt: str,
    ) -> str:
        result = await graph.ainvoke(
            {'messages': [{'role': 'user', 'content': prompt}]}
        )
        logger.debug(f'Result of agent {self.agent.name.name}: {result}')
        output_messages = result.get('messages', [])
        if not output_messages:
            raise RuntimeError('LangChain agent returned no messages')
        message = output_messages[-1]
        if not isinstance(message, AIMessage):
            raise TypeError('LangChain agent did not return an AIMessage')
        logger.debug(
            f'Usage metadata of agent {self.agent.name.name}: {message.usage_metadata}'
        )
        content = self._message_content(message)
        if not content:
            raise RuntimeError('LangChain agent returned an empty message')
        return content

    @alwrapper(context='AgentLogic')
    async def generate_message(self, audience: Audience) -> Message:
        """Generate one visible utterance from the player's personal context."""
        await self._prepare_memory()
        prompt = self._maker.build_conversation()
        content = await self._invoke(graph=self.conversation_agent, prompt=prompt)
        logger.debug(f'Message of {self.agent.name.name}: {content}')
        return Message(
            id=self.shared.next_message_id(),
            type=MessageType.MESSAGE,
            source=self.agent.name,
            content=content,
            audience=audience,
        )

    @alwrapper(context='AgentLogic')
    async def generate_vote(self, audience: Audience) -> VoteEvent:
        """Generate and validate a vote against a living player."""
        await self._prepare_memory()
        candidates = self._maker._voting_candidates()
        prompt = self._maker.build_voting(candidates=candidates)
        content = await self._invoke(
            graph=self.voting_agent,
            prompt=prompt,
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

    @alwrapper(context='AgentLogic')
    async def answer_question(
        self,
        audience: Audience,
        question: str,
    ) -> Message:
        """Generate an in-character answer using the player's own memory."""
        await self._prepare_memory()
        prompt = self._maker.build_answer(question=question)
        content = await self._invoke(graph=self.conversation_agent, prompt=prompt)
        logger.debug(f'Answer of {self.agent.name.name}: {content}')
        return Message(
            id=self.shared.next_message_id(),
            type=MessageType.MESSAGE,
            source=self.agent.name,
            content=content,
            audience=audience,
        )
