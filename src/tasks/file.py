from tasks.abstract import Task
from pydantic import Field
from typing import Optional


class FileNotFoundError(Exception):
    """File not found error"""
    pass



class FileReadTask(Task):
    """Task for reading a file."""
    path: str = Field(..., min_length=1)
    result: Optional[bytes] = None
    
    async def execute(self):
        """
            Execute the task. If the file does not exist, raise FileNotFoundError.
            Call must be asyncronous and not block the event loop.
            The result attribute must be set to the file content.
        """
        