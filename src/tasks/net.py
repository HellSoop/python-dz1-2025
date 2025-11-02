import aiohttp
from typing import Optional
from pydantic import Field
from tasks.abstract import Task


class HttpDownloadTask(Task):
    """Task for downloading a file from the internet"""
    url: str = Field(..., min_length=1)
    result: Optional[bytes] = None

    async def execute(self):
        """
            Execute the task.
            Call must be asyncronous and not block the event loop.
            The result attribute must be set to the response content.
        """
        async with aiohttp.ClientSession() as session:
            response = await session.get(self.url)
            self.result = await response.read()
