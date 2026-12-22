from loguru import logger
from pydantic import BaseModel, NonNegativeInt

from schemas.enums import (
    AgentName,
    AgentStatus,
    Audience,
    DecisionAction,
    MessageType,
    Role,
)


class Agent(BaseModel):
    """Agent schema

    Attrs:
        name (AgentName): name
        role (Role): role
        status (AgentStatus): status, Default to ALIVE.

    """

    name: AgentName
    role: Role
    status: AgentStatus = AgentStatus.ALIVE

    def __hash__(self) -> int:
        return hash(self.name.name)

    def kill(self) -> None:
        self.status = AgentStatus.ELIMINATED
        logger.info(f'Kill {self.name.name}')


class Ask(BaseModel):
    """Ask to agent

    Attrs:
        target: (AgentName): to agent (if All, to all agents from audience)
        content (str): message text

    """

    target: AgentName
    content: str


class Message(BaseModel):
    """Message for agent conversation.

    Attrs:
        id (NonNegativeInt): message id
        type (MessageType): message type
        source (AgentName): message author
        content (str): message text
        audience (Audience): intended audience (ALL or MAFIA_ONLY)

    """

    id: NonNegativeInt
    type: MessageType
    source: AgentName
    content: str
    audience: Audience


class VoteEvent(BaseModel):
    """Vote event submitted by an agent.

    Attrs:
        source (AgentName): voter
        target: (AgentName): agent to eliminate
        audience (Audience): intended audience (ALL or MAFIA_ONLY)

    """

    source: AgentName
    target: AgentName
    audience: Audience


class Decision(BaseModel):
    """Decision from the human host.

    Used at HOST_DECISION phase to finalise day-vote results.

    Attrs:
        action (DecisionAction): Decision action
        target (AgentName): Agent to eliminate
        day_vote: result of day voting

    """

    action: DecisionAction = DecisionAction.SKIP
    target: AgentName
    day_vote: AgentName = AgentName.NoOne
    update: bool = False


class Memory(BaseModel):
    """Subjective, compact memory owned by one agent.

    Attrs:
        summary (str): summary of messages
        visible_tail (list[PositiveInt]): tail of visible messages ids
        last_summarized (PositiveInt): last summarized message id

    """

    summary: str = ''
    visible_tail: list[NonNegativeInt] = []
    last_summarized: NonNegativeInt = 0
