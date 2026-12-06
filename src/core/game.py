import asyncio
from collections import Counter

from loguru import logger
from ollama import AsyncClient

from config import MafiaSettings
from schemas import (
    Agent,
    AgentByNameError,
    AgentName,
    Audience,
    GamePhase,
    HostDecisionAction,
    Message,
    MessageType,
    NotaliveAgentError,
    VoteEvent,
)

from .agent import AgentLogic
from .shared import Shared


class Game:
    """Game manager.

    Runs an asyncio game loop as a background task once a game is started.
    Manages all AI agents.

    The cycle per round:
    BEGIN →
    NIGHT → NIGHT_VOTE → RESOLVE_NIGHT → DAY → DAY_VOTE → HOST_DECISION
    → (next NIGHT | GAME_OVER)

    """

    def __init__(
        self,
        settings: MafiaSettings,
        shared: Shared,
        ollama: AsyncClient,
    ) -> None:
        self.settings = settings
        self.ollama = ollama
        self.shared = shared
        self.agents: dict[Agent, AgentLogic] = {}
        self._game_task: asyncio.Task | None = None  # type: ignore[type-arg]

    def _set_agent_logics(self) -> None:
        """Set agents logic"""
        if not self.shared.shuffled:
            logger.warning('Empty agents')
        for a in self.shared.shuffled:
            self.agents[a] = AgentLogic(
                agent=a,
                ollama=self.ollama,
                settings=self.settings,
                shared=self.shared,
            )

    def _restart(self) -> None:
        """Initialise roles/personas and launch the game loop.

        TODO: test me

        """
        self.shared.begin()
        self._set_agent_logics()
        self.shared.active()
        logger.info('Game clean and start.')

    def start_game_loop(self) -> None:
        """Initialise roles/personas and launch the game loop.

        TODO: test me

        """
        if self.shared.game_active:
            logger.info('A game is already in progress.')
            return

        self._game_task = asyncio.create_task(self._run_game_loop())
        logger.info('Game loop start.')

    def stop_game_loop(self) -> None:
        """Clear game

        TODO: test me

        """
        if self._game_task is not None and not self._game_task.done():
            self._game_task.cancel()
        self.agents.clear()
        self.shared.clear()
        logger.info('Game loop stop.')

    def _get_agent_by_name(self, target: AgentName) -> Agent:
        """Get agent by agent name

        Args:
            target (AgentName): agnet name

        Raises:
            AgentByNameError: agent npt exists

        Returns:
            Agent: agent

        TODO: test me

        """
        try:
            return [k for k in self.agents.keys() if k.name is target][0]
        except IndexError as err:
            raise AgentByNameError(err.__str__())

    async def _run_game_loop(self) -> None:  # noqa: C901
        """Main finite-state-machine game loop.

        TODO: test me
        """
        try:
            while True:
                if self.shared.game_need_restart:
                    self._restart()
                if self.shared.game_active:
                    logger.info('--- NIGHT ---')
                    self.shared.phase = GamePhase.NIGHT
                    await self._run_speak_phase(audience=Audience.MAFIA_ONLY)

                    logger.info('--- NIGHT_VOTE ---')
                    self.shared.phase = GamePhase.NIGHT_VOTE
                    night_votes = await self._collect_votes(
                        audience=Audience.MAFIA_ONLY
                    )
                    self._publish_votes(votes=night_votes)

                    logger.info('--- RESOLVE_NIGHT ---')
                    self.shared.phase = GamePhase.RESOLVE_NIGHT
                    to_eliminate = self._resolve_votes(votes=night_votes)
                    try:
                        self.shared.alive_agent_by_name(name=to_eliminate).kill()
                        self.shared.set_status()
                    except NotaliveAgentError:
                        ...
                    if self._check_and_handle_win():
                        break

                    logger.info('--- DAY ---')
                    self.shared.phase = GamePhase.DAY
                    await self._run_speak_phase(audience=Audience.ALL)

                    logger.info('--- DAY_VOTE ---')
                    self.shared.phase = GamePhase.DAY_VOTE
                    day_votes = await self._collect_votes(audience=Audience.ALL)
                    self._publish_votes(votes=day_votes)

                    logger.info('--- HOST_DECISION ---')
                    self.shared.phase = GamePhase.HOST_DECISION
                    self.shared.host_decision.action = HostDecisionAction.WAIT
                    self.shared.host_decision.day_vote = self._resolve_votes(
                        votes=day_votes
                    )
                    self.shared.host_decision.update = True
                    await self._wait_for_host_decision(votes=day_votes)
                    if self._check_and_handle_win():
                        break

                    self.shared.round + 1

                await asyncio.sleep(0.17)

        except asyncio.CancelledError:
            logger.warning('Game loop cancelled')
        except Exception as err:
            logger.warning(f'{err.__str__()}')
        finally:
            self.shared.game_active = False
            logger.info('Game loop ended')

    async def _safe_generate(
        self,
        logic: AgentLogic,
        audience: Audience,
        count: int = 1,
    ) -> None:
        """Generate any count of messages safely

        Args:
            logic (AgentLogic): agent logic
            audience (Audience): target for messaging
            count (int) of generated messages. Default to 1.

        TODO: test me
        TODO: is sleepe release loop?
        """
        while count > 0:
            try:
                message = await logic.generate_message(audience=audience)
                self.shared.messages.append(message)

            except Exception as exc:
                logger.warning(
                    f'Agent {logic.agent.name.name} generate_message failed: '
                    f'{exc.__class__.__name__}: {exc.__str__()}'
                )
            count -= 1
            logger.info(
                f'Agent {logic.agent.name.name} generates message, and has count '
                f'left:{count}'
            )
            await asyncio.sleep(0)

    def _sources(self, audience: Audience) -> set[Agent]:
        """Generate sources for messaging and voting

        Args:
            audience (Audience): audience for current action

        Returns:
            set[Agent]: sources

        TODO: test me
        """
        return set(
            self.shared.mafia
            if audience is Audience.MAFIA_ONLY
            else self.shared.mafia + self.shared.citizen
        ).intersection(self.shared.alive)

    async def _run_speak_phase(self, audience: Audience) -> None:
        """Request agents to generate messages during NIGHT or DAY speaking phase.

        Args:
            audience (Audience): audience for current speaking

        TODO: test me
        TODO: randomly count of messages (based on persona character)

        """
        sources = self._sources(audience=audience)
        tasks: list[asyncio.Task] = []

        try:
            async with asyncio.TaskGroup() as tg:
                for agent in sources:
                    logic = self.agents[agent]
                    tasks.append(
                        tg.create_task(
                            self._safe_generate(logic=logic, audience=audience)
                        )
                    )
        except Exception as exc:
            # TaskGroup should not surface exceptions now, but keep fallback
            logger.error(
                f'Message generation failed: {exc.__class__.__name__}: {exc.__str__()}'
            )

    @staticmethod
    def _resolve_votes(votes: list[VoteEvent]) -> AgentName:
        """Return the target with a strict majority.

        A strict majority requires more than half of all cast votes for a single
        candidate.

        Args:
            votes: List of VoteEvents cast by agents.

        Returns:
            AgentName of the candidate to eliminate.

        TODO: test me

        """
        if not votes:
            return AgentName.NoOne

        counter = Counter(v.target for v in votes)
        top_target, top_count = counter.most_common(1)[0]

        if top_count > len(votes) / 2:
            return top_target

        return AgentName.NoOne

    async def _collect_votes(self, audience: Audience) -> list[VoteEvent]:
        """Generate any count of voting safely

        Args:
            agent (Agent): agent
            message_task (MessageTask): task for messaging

        TODO: test me
        """
        sources = self._sources(audience=audience)

        tasks: list[asyncio.Task] = []

        try:
            async with asyncio.TaskGroup() as tg:
                for agent in sources:
                    tasks.append(
                        tg.create_task(
                            self.agents[agent].generate_vote(audience=audience)
                        )
                    )

        except Exception as exc:
            # TaskGroup should not surface exceptions now, but keep fallback
            logger.error(
                f'Message generation failed: {exc.__class__.__name__}: {exc.__str__()}'
            )

        return [task.result() for task in tasks if not isinstance(task, Exception)]

    def _publish_votes(self, votes: list[VoteEvent]) -> None:
        """Publishe votes as messages

        Args:
            votes (list[VoteEvent]): votes

        TODO: test me
        TODO: make a text message from vote

        """
        for vote in votes:
            self.shared.messages.append(
                Message(
                    type=MessageType.VOTE,
                    source=vote.source,
                    content=vote.target.name,
                    audience=vote.audience,
                )
            )

    async def _wait_for_host_decision(self, votes: list[VoteEvent]) -> None:
        """Block until the host submits a decision, then resolve the elimination.

        Args:
            votes (list[VoteEvent]): day votes for majority resolution
            (used for APPROVE action).

        Returns:
            Agent: agent_to eliminate.

        TODO: raise if no elimination
        TODO: test me

        """
        if self.shared.host_decision.action is HostDecisionAction.SKIP:
            return

        while self.shared.host_decision.action is HostDecisionAction.WAIT:
            await asyncio.sleep(0.17)

        if self.shared.host_decision.action == HostDecisionAction.APPROVE:
            try:
                decision = self._get_agent_by_name(
                    target=self.shared.host_decision.day_vote
                )
                decision.kill()
            except AgentByNameError:
                ...

        if self.shared.host_decision.action == HostDecisionAction.OVERRIDE:
            try:
                decision = self._get_agent_by_name(
                    target=self.shared.host_decision.target
                )
                decision.kill()
            except AgentByNameError:
                ...
        self.shared.set_status()
        self.shared.host_decision.day_vote = AgentName.NoOne
        self.shared.host_decision.action = HostDecisionAction.SKIP

    def _check_and_handle_win(self) -> bool:
        """Check win conditions and set GAME_OVER phase if the game has ended.

        Returns:
            True if the game is over, False if it should continue.

        TODO: test me

        """
        if self.shared.game_active:
            if len(self.shared.mafia) == 0:
                logger.info('Citizens win: all mafia eliminated')
                self.shared.phase = GamePhase.GAME_OVER
                self.shared.game_active = False
                return True

            if len(self.shared.citizen) == 0:
                logger.info('Mafia wins: citizens are eliminated')
                self.shared.phase = GamePhase.GAME_OVER
                self.game_active = False
                return True

            return False

        logger.info('Game isnt active')
        return True
