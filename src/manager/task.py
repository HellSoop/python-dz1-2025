
from typing import Optional
from enum import Enum
from asyncio import Event
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from tasks.abstract import Task


class TaskStatus(str, Enum):
    """Task status"""
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"

class QueueTask(BaseModel):
    """Queue task"""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    task: Task
    status: TaskStatus = TaskStatus.PENDING
    failed: Optional[Exception] = None
    completed_event: Event = Field(default_factory=Event)


class TaskInPriorityList(BaseModel):
    """Task representation for priority list in AsyncTaskQueue"""
    id: UUID
    priority: int = Field(..., ge=0, le=100)
