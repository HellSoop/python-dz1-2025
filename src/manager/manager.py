import asyncio
from typing import Optional
from bisect import insort
from uuid import UUID
from tasks.abstract import Task
from manager.task import TaskStatus, QueueTask, TaskInPriorityList

class QueueNotStartedError(Exception):
    """Queue not started"""
    pass


# Соглашение в Python: всё, что начинается с подчёркивания, это приватные методы и атрибуты.
# Всё остальное — публичные методы и атрибуты.
# Те методы, которые начинаются с подчёркивания можете не писать, если вы не считаете их нужными для вашей реализации, но 
# публичные методы должны быть реализованы и проходить тесты.
class AsyncTaskQueue:

    """Asynchronous queue manager"""
    def __init__(self, max_workers: int = 3) -> None:
        self.max_workers = max_workers
        self.priority_list: list[TaskInPriorityList] = []
        self.tasks: dict[UUID, QueueTask] = {}
        self._running = False
        self.workers: list[asyncio.Task] = []
        self.got_active_tasks_event = asyncio.Event()

    async def start(self) -> None:
        """
            Start the queue
        """
        self._running = True
        for _ in range(self.max_workers):
            self.workers.append(asyncio.create_task(self._worker()))
            
    async def stop(self) -> None:
        """
            Stop the queue
        """
        self._running = False
        await asyncio.gather(*self.workers)
        self.workers.clear()
    
    async def _remove_task(self, task_id: UUID) -> None:
        """
            Removes task from the queue and other task related data structures
        """
        if self.tasks[task_id].status == TaskStatus.RUNNING:
            raise RuntimeError('Attempting to remove a running task')

        if self.tasks[task_id].status == TaskStatus.PENDING:
            for i in range(len(self.priority_list)):
                if self.priority_list[i].id == task_id:
                    self.priority_list.pop(i)
                    break

        del self.tasks[task_id]
    
    async def _worker(self) -> None:
        """
            Worker coroutine that executes tasks
            When start executing a task, it sets its status to TaskStatus.RUNNING
            When the task is finished, it sets its status to TaskStatus.DONE if it was successful
            if it was not successful, it sets its status to TaskStatus.FAILED and sets the failed attribute to the exception
        """
        while self._running:
            while self.priority_list:
                task_data = self.priority_list.pop()
                if not self.priority_list:
                    self.got_active_tasks_event.clear()

                task = self.tasks[task_data.id]
                task.status = TaskStatus.RUNNING

                try:
                    await task.task.execute()
                    task.status = TaskStatus.DONE
                except Exception as ex:
                    task.status = TaskStatus.FAILED
                    task.failed = ex
                
                task.completed_event.set()
            
            await self.got_active_tasks_event.wait()
    
    async def add_task(self, task: Task) -> None:
        """
            Add a task to the queue. Must work, even if the queue is stopped.
            If task id is already in the queue, this call must raise ValueError.
        """
        if not isinstance(task, Task):
            raise ValueError(f"Expected <Task> type, got <{type(task)}>")
        if task.id in self.tasks:
            raise ValueError(f'Task is already in the queue')

        self.tasks[task.id] = QueueTask(task=task)
        insort(self.priority_list, TaskInPriorityList(id=task.id, priority=task.priority), key=lambda t: t.priority)
        self.got_active_tasks_event.set()

    
    async def remove_task(self, task_id: UUID) -> None:
        """
            Remove a task from the queue. Must work, even if the queue is stopped.
            If the task is not found, this call must raise ValueError.
        """
        if not task_id in self.tasks:
            raise ValueError('No such task in the queue')
        
        await self._remove_task(task_id)

    async def wait_for_task(self, task_id: UUID) -> tuple[TaskStatus, Optional[Exception]]:
        """
            Wait for a task to finish. After this call, the task is removed from the queue.
            If the queue is stopped, this call must raise QueueNotStartedError.
            If the task is not found, this call must raise ValueError.
        """
        if not task_id in self.tasks:
            raise ValueError('No such task in the queue')
        if not self._running:
            raise QueueNotStartedError
        
        await self.tasks[task_id].completed_event.wait()
        res = self.tasks[task_id].status, self.tasks[task_id].failed

        await self._remove_task(task_id)
        return res

    async def get_task_status(self, task_id: UUID) -> TaskStatus:
        """
            Get the status of a task. If the queue is stopped, this call must raise QueueNotStartedError.
            If the task is not found, this call must raise ValueError.
        """
        if not task_id in self.tasks:
            raise ValueError('No such task in queue')
        
        return self.tasks[task_id].status


