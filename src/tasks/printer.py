import asyncio
from pydantic import Field
from tasks.abstract import Task


class PrinterTask(Task):
    print_str: str = Field('default')
    delay: int = Field(3)

    async def execute(self) -> None:
        await asyncio.sleep(self.delay)
        print(self.print_str)
