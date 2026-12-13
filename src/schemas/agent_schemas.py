from datetime import datetime

from pydantic import BaseModel, Field

from .enums import AgentName, Audience, GamePhase
from .game_schemas import Agent


class GameEvent(BaseModel):
    """Append-only event in the game history.

    The same journal contains public and mafia-only events. Visibility must be
    checked before events are exposed to an agent.

    """

    id: int
    round: int
    phase: GamePhase
    audience: Audience
    source: AgentName
    content: str
    created_at: datetime


class AgentMemory(BaseModel):
    """Subjective, compact memory owned by one agent."""

    summary: str = ''
    beliefs: list[str] = Field(default_factory=list)
    suspicions: dict[AgentName, str] = Field(default_factory=dict)
    visible_tail: list[int] = Field(default_factory=list)
    last_summarized_event_id: int = 0


class MemoryUpdate(BaseModel):
    """Structured result returned by the per-agent summarizer."""

    summary: str
    beliefs: list[str] = Field(default_factory=list)
    suspicions: dict[AgentName, str] = Field(default_factory=dict)


class GameState(BaseModel):
    """Serializable state for the LangGraph dialogue orchestration.

    START
    -> select_speaker
    -> build_agent_context
    -> summarize_if_needed
    -> invoke_agent
    -> validate_message
    -> append_event
    -> route
        | utterances < n -> select_speaker
        | utterances == n -> phase_end
    """

    round: int
    phase: GamePhase
    utterances_in_phase: int = 0
    max_utterances: int = 20

    agents: dict[AgentName, Agent] = Field(default_factory=dict)
    alive_agents: list[AgentName] = Field(default_factory=list)

    events: list[GameEvent] = Field(default_factory=list)
    memories: dict[AgentName, AgentMemory] = Field(default_factory=dict)

    next_speaker: AgentName | None = None
    last_message: GameEvent | None = None
