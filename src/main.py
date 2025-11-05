import asyncio
from manager.manager import AsyncTaskQueue
from tasks.printer import PrinterTask


async def main():
    queue = AsyncTaskQueue()
    await queue.start()

    await queue.add_task(PrinterTask(priority=1, print_str='here1', delay=2))
    t2 = PrinterTask(priority=1, print_str='here2', delay=5)
    await queue.add_task(t2)
    await queue.wait_for_task(t2.id)

    await queue.add_task(PrinterTask(priority=1, print_str='here3', delay=2))
    t4 = PrinterTask(priority=1, print_str='here4', delay=3)
    await queue.add_task(t4)
    await queue.wait_for_task(t4.id)


asyncio.run(main())
