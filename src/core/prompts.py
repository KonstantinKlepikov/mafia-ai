from functools import cached_property

from loguru import logger

from schemas import (
    MEMORY_PATH,
    Agent,
    AgentName,
    Audience,
    GamePhase,
    Memory,
    Message,
    Role,
    VotingError,
)
from utils import lwrapper

from .shared import Shared


class PromptMaker:
    """Make a prompts for agents"""

    def __init__(self, agent: Agent, memory: Memory, shared: Shared) -> None:
        self.agent = agent
        self.memory = memory
        self.shared = shared

    @lwrapper(context='PromptMaker')
    def _read_prompt(self, filename: str) -> str:
        """Read prompt from .md file or return default fallback

        Args:
            filename (str): filename for reading

        Returns:
            str: prompt text

        TODO: test me
        TODO: not async
        """
        path = MEMORY_PATH / filename
        if path.is_file():
            content = path.read_text().strip()
            if content:
                return content
        raise ValueError(f'Empty prompt for {self.agent.name.name} and {filename=}.')

    @cached_property
    @lwrapper(context='PromptMaker')
    def _base_prompt(self) -> str:
        return self._read_prompt('BASE.md')

    @cached_property
    @lwrapper(context='PromptMaker')
    def _mafia_role_prompt(self) -> str:
        return self._read_prompt('MAFIA.md')

    @cached_property
    @lwrapper(context='PromptMaker')
    def _citizen_role_prompt(self) -> str:
        return self._read_prompt('CITIZEN.md')

    @cached_property
    @lwrapper(context='PromptMaker')
    def citizen_summary_prompt(self) -> str:
        return self._read_prompt('SUMMARY-CITIZEN.md')

    @cached_property
    @lwrapper(context='PromptMaker')
    def mafia_summary_prompt(self) -> str:
        return self._read_prompt('SUMMARY-MAFIA.md')

    @lwrapper(context='PromptMake')
    def _company(self) -> str:
        """Company for conversation template

        Returns:
            str: prompt

        TODO: test me

        """
        if self.agent.role is Role.MAFIA:
            alive = ', '.join(n.name.name for n in self.shared.alive)
            prompt = f'Names of alive players: {alive}.'
        if self.agent.role is Role.MAFIA:
            mafia = ', '.join(
                n.name.name for n in self.shared.alive if n.role is Role.MAFIA
            )
            citizens = ', '.join(
                n.name.name for n in self.shared.alive if n.role is Role.CITIZEN
            )
            prompt = (
                f'Names of alive citizen players: {citizens}.\n'
                f'Names of alive mafia players: {mafia}.'
            )
        return prompt

    def summary_prompt(self, memory: str, conversation: str) -> str:
        """Summary prompt

        Args:
            memory (str): memory
            conversation (str): conversation to memorisation

        Returns:
            str: memory prompt
        """
        if self.agent.role is Role.CITIZEN:
            sprompt = self.citizen_summary_prompt
        if self.agent.role is Role.MAFIA:
            sprompt = self.mafia_summary_prompt
        alive = self._company()
        return (
            f'{sprompt}'
            f'Player name: {self.agent.name.name} '
            f'Player role: {self.agent.role.value} '
            f'{alive} '
            f'Previous memory: {memory} '
            f'Conversation: {conversation}'
        )

    @lwrapper(context='AgentLogic')
    def visible(self) -> list[Message]:
        """Return only messages the agent is allowed to observe.

        TODO: test me

        """
        return [
            msg
            for msg in self.shared.messages
            if msg.audience is Audience.ALL
            or (msg.audience is Audience.MAFIA_ONLY and self.agent.role is Role.MAFIA)
        ]

    @staticmethod
    @lwrapper(context='PromptMaker')
    def format_msg(messages: list[Message]) -> str:
        """Render messages for prompts and summarization.

        TODO: test me
        """
        return '\n'.join(f'{msg.source.name}: {msg.content}' for msg in messages)

    @lwrapper(context='MemoryLogic')
    def _recent_messages(self) -> list[Message]:
        """Return the unsummarized visible tail after memory preparation.

        Returns:
            list[Message]: recent messages

        TODO: test me

        """
        return [msg for msg in self.visible() if msg.id in self.memory.visible_tail]

    @lwrapper(context='PromptMake')
    def _memory_and_messages(self) -> str:
        """Memory and messages, knowed by agent

        Returns:
            list[str]: prompt

        TODO: test me

        """
        msg = self._recent_messages()
        parts = (
            # f'Summaraised conversation of players: {self.memory.summary}.' if self.memory.summary else ',
            f'Tail of the conversation:\n{self.format_msg(msg)}' if msg else '',
        )
        prompt = '\n'.join(parts)
        return prompt

    @cached_property
    @lwrapper(context='PromptMaker')
    def vote_action_template(self) -> str:
        return (
            'It is time to vote. Choose exactly one of these living '
            'players: {candidates}. Respond with only the name.'
        )

    @cached_property
    @lwrapper(context='PromptMaker')
    def ask_action_template(self) -> str:
        return 'The Mayjor asks: {question}. Answer concisely.'

    @lwrapper(context='PromptMaker')
    def _day_or_night_conversation(self) -> str:
        return (
            'Now is a public day discussion'
            if self.shared.phase is GamePhase.DAY
            else 'Now is a night discussion for Mafia members'
        )

    @lwrapper(context='PromptMaker')
    def _start_conversation(self) -> str:
        return (
            'None of the players have spoken yet. '
            'You start the conversation with other players.'
            if not self.shared.messages and not self.memory.summary
            else 'Сontinue the conversation with other players.'
        )

    @lwrapper(context='PromptMaker')
    def _build_conversation_context(self) -> str:
        """Build conversation context

        Returns:
            str: prompt containing the conversation context

        TODO: test me

        """
        parts = (
            self._day_or_night_conversation(),
            self._start_conversation(),
            self._company(),
            self._memory_and_messages(),
        )
        return '\n'.join(parts)

    @lwrapper(context='PromptMaker')
    def build_conversation(self) -> str:
        """Build the agent prompt from available base and role and persona files.

        Returns:
            str: prompt for messaging

        TODO: test me

        """
        role = (
            self._mafia_role_prompt
            if self.agent.role is Role.MAFIA
            else self._citizen_role_prompt
        )
        character = self._read_prompt(f'{self.agent.name.value}.md')
        context = self._build_conversation_context()
        prompt = self._base_prompt.format(
            name=self.agent.name.name,
            role=role,
            character=character,
            context=context,
        )
        logger.debug(f'Conversation prompt {self.agent.name.name}: {prompt}')
        return prompt

    @lwrapper(context='PromptMaker')
    def _voting_candidates(self) -> list[AgentName]:
        """Candidates for voting

        Raises:
            VotingError: No valid vote candidates are alive

        Returns:
            list[AgentName]: candidates

        TODO: test me

        """
        eligible = (
            [agent for agent in self.shared.alive if agent.role is Role.CITIZEN]
            if self.shared.phase is GamePhase.NIGHT and self.agent.role is Role.MAFIA
            else self.shared.alive
        )
        candidates = [agent.name for agent in eligible]
        if not candidates:
            raise VotingError('No valid vote candidates are alive')
        logger.debug(
            f'Voting candidates for agent {self.agent.name.name}: {candidates}'
        )
        return candidates

    @lwrapper(context='PromptMaker')
    def _day_or_night_voting(self) -> str:
        """Voting context for day or night phase

        Returns:
            str: prompt

        FIXME: make me me
        TODO: test me
        """
        return ''

    @lwrapper(context='PromptMaker')
    def _build_voting_context(self, candidates: list[AgentName]) -> str:
        """Build voting context

        Args:
            candidates (list[AgentName]): list of voting candidates

        Returns:
            str: prompt containing the voting context

        TODO: test me
        """
        cand = ', '.join(candidate.name for candidate in candidates)
        parts = (
            self._day_or_night_voting(),
            self._memory_and_messages(),
            self.vote_action_template.format(candidates=cand),
        )
        return ''.join(parts)

    @lwrapper(context='PromptMaker')
    def build_voting(self, candidates: list[AgentName]) -> str:
        """Build the agent prompt for voting.

        Args:
            candidates (list[AgentName]): list of voting candidates

        Returns:
            str: prompt for voting

        TODO: test me

        """
        role = (
            self._mafia_role_prompt
            if self.agent.role is Role.MAFIA
            else self._citizen_role_prompt
        )
        character = self._read_prompt(f'{self.agent.name.value}.md')
        context = self._build_voting_context(candidates=candidates)
        prompt = self._base_prompt.format(
            name=self.agent.name.name,
            role=role,
            character=character,
            context=context,
        )
        logger.debug(f'Voting prompt {self.agent.name.name}: {prompt}')
        return prompt

    @lwrapper(context='PromptMaker')
    def build_answer(self, queation: str) -> str:
        """Build the agent answer for QA.

        Args:
             queation (str): mayjor question

        Returns:
            str: prompt for QA

        FIXME: make me me
        TODO: test me

        """
        return ''
