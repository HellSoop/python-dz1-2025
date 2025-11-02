from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID
from tasks.abstract import Task
from enum import Enum
from typing import Optional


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


class TaskInPriorityList(BaseModel):
    """Task representation for priority list in AsyncTaskQueue"""
    id: UUID
    priority: int = Field(..., ge=0, le=100)
