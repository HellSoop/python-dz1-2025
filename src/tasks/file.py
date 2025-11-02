import os
import asyncio
import aiofiles
from typing import Optional
from pydantic import Field
from tasks.abstract import Task

class FileNotFoundError(Exception):
    """File not found error"""
    pass



class FileReadTask(Task):
    """Task for reading a file."""
    path: str = Field(..., min_length=1)
    result: Optional[bytes] = None
    
    async def execute(self) -> None:
        """
            Execute the task. If the file does not exist, raise FileNotFoundError.
            Call must be asyncronous and not block the event loop.
            The result attribute must be set to the file content.
        """
        file_exists = await asyncio.to_thread(os.path.exists, self.path)
        if not file_exists:
            raise FileNotFoundError

        async with aiofiles.open(self.path, 'rb') as f:
            self.result = await f.read()
