from pydantic import BaseModel, Field, ConfigDict
from uuid import UUID
from tasks.abstract import Task
from enum import Enum
from typing import Optional, Union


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
