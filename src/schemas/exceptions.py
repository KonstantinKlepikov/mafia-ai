from loguru import logger


class RootException(Exception):
    """Root prpoject exception"""

    def __init__(self, msg=''):  # noqa: B042
        self.msg = msg
        logger.warning(msg)

    def __str__(self):
        return self.msg


class VotingError(RootException):
    """Voting error"""


class AgentByNameError(RootException):
    """Voting error"""


class NotaliveAgentError(RootException):
    """Not alive agent"""
