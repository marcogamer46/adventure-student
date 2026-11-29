"""TODO: implement your character's immutable, canonical public identity."""
from src.api import CharacterDefinition


class Character:
    """Character(agent_id); expose a read-only str agent_id property."""

    def __init__(self, agent_id: str) -> None:
        # Build the canonical definition up front so bad ids fail immediately.
        self._definition = CharacterDefinition(agent_id)
        self._agent_id = self._definition.agent_id

    @property
    def agent_id(self) -> str:
        return self._agent_id
