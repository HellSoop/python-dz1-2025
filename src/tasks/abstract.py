from abc import ABC, abstractmethod
from pydantic import BaseModel, Field
from uuid import UUID, uuid4


class Task(ABC, BaseModel):
    """Abstract task"""
    id: UUID = Field(..., default_factory=uuid4)

    """Priority is a number from 0 to 100. 100 is the highest priority."""
    priority: int = Field(..., ge=0, le=100)

    @abstractmethod
    async def execute(self):
        """Execute the task"""
        raise NotImplementedError

