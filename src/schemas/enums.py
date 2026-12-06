from enum import Enum
from typing import TypeVar

T = TypeVar('T', bound=Enum)


class AgentName(Enum):
    """Agent name"""

    Mayjor = 0
    Fatman = 1
    Rampage = 2
    QAnon = 3
    Vicount = 4
    Martha = 5
    Femme = 6
    Anxious = 7
    Archivist = 8
    Muse = 9
    Dolt = 10
    NoOne = 11
    All = 12

    @classmethod
    def nonsystem(cls: type[T]) -> list[T]:
        return [e for e in cls if e.value not in [0, 11, 12]]


class Role(str, Enum):
    """Agent role in the game."""

    CITIZEN = 'CITIZEN'
    MAFIA = 'MAFIA'
    SYSTEM = 'SYSTEM'


class GamePhase(str, Enum):
    """Game cycle phase.

    Includes intermediate states for voting rounds and game-over.

    """

    BEGIN = 'BEGIN'
    NIGHT = 'NIGHT'
    NIGHT_VOTE = 'NIGHT_VOTE'
    RESOLVE_NIGHT = 'RESOLVE_NIGHT'
    DAY = 'DAY'
    DAY_VOTE = 'DAY_VOTE'
    HOST_DECISION = 'HOST_DECISION'
    GAME_OVER = 'GAME_OVER'

    @classmethod
    def nonsystem(cls: type[T]) -> list[T]:
        return [e for e in cls if e.value not in ['BEGIN', 'GAME_OVER']]


class Audience(str, Enum):
    """Intended audience for a message.

    - `ALL`: all living agents
    - `MAFIA_ONLY`: mafia members only

    """

    ALL = 'ALL'
    MAFIA_ONLY = 'MAFIA_ONLY'


class AgentStatus(str, Enum):
    """Current container/game status of an agent."""

    ALIVE = 'ALIVE'
    ELIMINATED = 'ELIMINATED'


class HostDecisionAction(str, Enum):
    """Possible actions a host can take at the HOST_DECISION phase.

    - APPROVE decision
    - REJECT decision
    - OVERRIDE decision
    - NOTHING skip decision
    - WAIT for decision

    """

    APPROVE = 'APPROVE'
    REJECT = 'REJECT'
    OVERRIDE = 'OVERRIDE'
    NOTHING = 'NOTHING'
    WAIT = 'WAIT'
    SKIP = 'SKIP'


class MessageType(Enum):
    """Type of message"""

    MESSAGE = 0
    VOTE = 1
