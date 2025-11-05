import asyncio
from tasks.abstract import Task


class PrinterTask(Task):
    print_str: str = 'default'
    delay: int = 3

    async def execute(self) -> None:
        await asyncio.sleep(self.delay)
        print(self.print_str)
