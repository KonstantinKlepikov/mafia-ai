import random

from loguru import logger

from schemas import (
    Agent,
    AgentName,
    AgentStatus,
    Ask,
    Decision,
    GamePhase,
    Message,
    NotaliveAgentError,
    Role,
)


class Shared:
    """Shared data across game engine."""

    def __init__(self) -> None:
        self.alive: list[Agent] = []
        self.eliminated: list[Agent] = []
        self.mafia: list[Agent] = []
        self.citizen: list[Agent] = []
        self.shuffled: list[Agent] = []
        self.system = Agent(name=AgentName(0), role=Role.SYSTEM)
        self.round: int = 1
        self.phase: GamePhase = GamePhase.BEGIN
        self.messages: list[Message] = []
        self.asks: list[Ask] = []
        self.game_active: bool = False
        self.game_need_restart: bool = False
        self.decision: Decision = Decision(target=AgentName.NoOne)
        self.published_num: int = 0

    def init_roles(self) -> None:
        """Init roles.

        TODO: test me

        """
        mafia = random.sample(AgentName.nonsystem(), 3)
        self.mafia = [Agent(name=name, role=Role.MAFIA) for name in mafia]
        self.citizen = [
            Agent(name=name, role=Role.CITIZEN)
            for name in AgentName.nonsystem()
            if name not in mafia
        ]
        self.shuffled = self.mafia + self.citizen
        random.shuffle(self.shuffled)
        logger.info(f'Init agents: {[a.name.name for a in self.shuffled]}')

    def init_game_state(self) -> None:
        self.round = 1
        self.phase = GamePhase.BEGIN
        logger.info(f'Init game state with {self.round=} and {self.phase.value=}')

    def set_status(self) -> None:
        """Set statuses of agents

        TODO: test me

        """
        self.alive = [a for a in self.shuffled if a.status is AgentStatus.ALIVE]
        self.eliminated = [
            a for a in self.shuffled if a.status is AgentStatus.ELIMINATED
        ]
        logger.info('Set status')

    def alive_agent_by_name(self, name: AgentName) -> Agent:
        """Get agent by name

        Args:
            name (AgentName): agent name

        Raise:
            NotaliveAgentError

        Returns:
            Agent: agent

        TODO: test me
        """
        agents = [a for a in self.alive if a.name is name]
        try:
            return agents[0]
        except IndexError:
            raise NotaliveAgentError(f'{name.name} not in alive')

    def get_ask(self) -> Ask:
        """Get first ask

        Raises:
            IndexError if no asks

        Return:
            Ask

        TODO: test me
        """
        return self.asks.pop(0)

    def next_message_id(self) -> int:
        return len(self.messages)

    def clear(self) -> None:
        self.alive = []
        self.eliminated = []
        self.mafia = []
        self.citizen = []
        self.shuffled = []
        self.round = 1
        self.phase = GamePhase.BEGIN
        self.messages = []
        self.asks = []
        self.game_active = False
        self.game_need_restart = False
        self.decision = Decision(target=AgentName.NoOne)
        self.published_num = 0
        logger.info('Shared is clear')

    def begin(self) -> None:
        self.clear()
        self.init_roles()
        self.set_status()
        self.messages.clear()
        self.init_game_state()
        logger.info('Shared begin')

    def active(self) -> None:
        self.game_active = True
        logger.info('Shared active -> True')

    def pause(self) -> str:
        """Pause or resume game"""
        logger.info(f'Shared {self.game_active=} before')
        if self.game_active:
            self.game_active = False
            logger.info(f'Shared {self.game_active=} after')
            return 'Game paused!'
        self.game_active = True
        logger.info(f'Shared {self.game_active=} after')
        return 'Game resumed!'
