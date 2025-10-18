from typing import Dict, Optional
from uuid import UUID
from tasks.abstract import Task
from manager.task import TaskStatus, QueueTask

class QueueNotStartedError(Exception):
    """Queue not started"""
    pass


# Соглашение в Python: всё, что начинается с подчёркивания, это приватные методы и атрибуты.
# Всё остальное — публичные методы и атрибуты.
# Те методы, которые начинаются с подчёркивания можете не писать, если вы не считаете их нужными для вашей реализации, но 
# публичные методы должны быть реализованы и проходить тесты.
class AsyncTaskQueue:
    _sleep_time = 1.

    """Asynchronous queue manager"""
    def __init__(self, max_workers: int = 3):
        self.max_workers = max_workers

    async def start(self):
        """
            Start the queue
        """
        raise NotImplementedError
            
    async def stop(self):
        """
            Stop the queue
        """
        raise NotImplementedError
    
    async def _pop_task(self) -> Optional[QueueTask]:
        """
            Pops most urgent task from the queue
        """
        raise NotImplementedError
    
    async def _remove_task(self, taskId: UUID):
        """
            Removes task from the queue and other task related data structures
        """
        raise NotImplementedError
    
    async def _worker(self):
        """
            Worker coroutine that executes tasks
            When start executing a task, it sets its status to TaskStatus.RUNNING
            When the task is finished, it sets its status to TaskStatus.DONE if it was successful
            if it was not successful, it sets its status to TaskStatus.FAILED and sets the failed attribute to the exception
        """
        raise NotImplementedError
            
    
    async def add_task(self, task: Task):
        """
            Add a task to the queue. Must work, even if the queue is stopped.
            If task id is already in the queue, this call must raise ValueError.
        """
        raise NotImplementedError
    
    async def remove_task(self, taskId: UUID):
        """
            Remove a task from the queue. Must work, even if the queue is stopped.
            If the task is not found, this call must raise ValueError.
        """
        raise NotImplementedError

    async def wait_for_task(self, taskId: UUID) -> (TaskStatus, Optional[Exception]):
        """
            Wait for a task to finish. After this call, the task is removed from the queue.
            If the queue is stopped, this call must raise QueueNotStartedError.
            If the task is not found, this call must raise ValueError.
        """
        raise NotImplementedError

    async def get_task_status(self, taskId: UUID) -> TaskStatus:
        """
            Get the status of a task. If the queue is stopped, this call must raise QueueNotStartedError.
            If the task is not found, this call must raise ValueError.
        """
        raise NotImplementedError


