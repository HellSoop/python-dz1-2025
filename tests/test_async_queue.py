import pytest
import asyncio
import aiofiles
from uuid import uuid4
from pathlib import Path
from tasks.abstract import Task
from manager.task import TaskStatus
from manager.manager import AsyncTaskQueue
from tasks.file import FileReadTask
from tasks.net import HttpDownloadTask


class DummyTask(Task):
    """Тестовая задача, просто ждет и возвращает значение."""
    value: int = 0
    delay: float = 0.1
    result: int = None

    async def execute(self):
        await asyncio.sleep(self.delay)
        self.result = self.value * 2


class FailingTask(Task):
    """Задача, которая всегда падает."""
    async def execute(self):
        raise RuntimeError("Intentional failure")


@pytest.fixture
async def queue():
    """Создает и запускает очередь перед тестом."""
    q = AsyncTaskQueue(max_workers=2)
    await q.start()
    yield q
    await q.stop()


@pytest.fixture
async def tmp_file(tmp_path: Path):
    """Создает временный файл для теста FileReadTask."""
    file_path = tmp_path / "example.txt"
    file_path.write_text("hello world", encoding="utf-8")
    return str(file_path)


@pytest.mark.asyncio
async def test_dummy_task_success(queue):
    task = DummyTask(priority=10, value=5)
    await queue.add_task(task)

    status, error = await queue.wait_for_task(task.id)

    assert status == TaskStatus.DONE
    assert error is None
    assert task.result == 10


@pytest.mark.asyncio
async def test_failing_task(queue):
    task = FailingTask(priority=50)
    await queue.add_task(task)

    status, error = await queue.wait_for_task(task.id)

    assert status == TaskStatus.FAILED
    assert isinstance(error, Exception)
    assert "Intentional failure" in str(error)


@pytest.mark.asyncio
async def test_file_read_task(queue, tmp_file):
    task = FileReadTask(priority=20, path=tmp_file)
    await queue.add_task(task)

    status, error = await queue.wait_for_task(task.id)

    assert status == TaskStatus.DONE
    assert error is None
    assert task.result is not None
    assert "hello world" in task.result.decode()


@pytest.mark.asyncio
async def test_file_read_task_not_found(queue):
    task = FileReadTask(priority=30, path="/nonexistent/path.txt")
    await queue.add_task(task)

    status, error = await queue.wait_for_task(task.id)

    assert status == TaskStatus.FAILED
    assert isinstance(error, Exception)


@pytest.mark.asyncio
async def test_task_priorities():
    """Проверяет, что задача с более высоким приоритетом выполняется первой."""
    results = []

    class RecordingTask(Task):
        priority: int
        async def execute(self):
            await asyncio.sleep(0.05)
            results.append(self.priority)

    queue = AsyncTaskQueue(max_workers=1)

    low = RecordingTask(priority=10)
    high = RecordingTask(priority=90)

    await queue.add_task(low)
    await queue.add_task(high)

    await queue.start()

    await asyncio.gather(
        queue.wait_for_task(low.id),
        queue.wait_for_task(high.id)
    )

    await queue.stop()

    assert results == [90, 10], f"Ожидалось [90, 10], получили {results}"



@pytest.mark.asyncio
async def test_http_download_task(mocker, queue):
    """Тестирует HttpDownloadTask с корректным моком асинхронного контекста."""

    # --- Мокаем ClientResponse ---
    class DummyResponse:
        async def read(self):
            return b"test-content"

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

    # --- Мокаем ClientSession ---
    class DummySession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url):  
            return DummyResponse() 

    mocker.patch("tasks.net.aiohttp.ClientSession", DummySession)

    task = HttpDownloadTask(priority=50, url="http://example.com")
    await queue.add_task(task)

    status, error = await queue.wait_for_task(task.id)

    assert status == TaskStatus.DONE
    assert error is None
    assert task.result == b"test-content"

@pytest.mark.asyncio
async def test_many_dummy_tasks(queue):
    """Проверяет, что очередь корректно обрабатывает >10 задач."""
    class DummyTask(Task):
        value: int
        result: int = None
        async def execute(self):
            await asyncio.sleep(0.01)
            self.result = self.value * 2

    tasks = [DummyTask(priority=i, value=i) for i in range(15)]
    for t in tasks:
        await queue.add_task(t)

    statuses = await asyncio.gather(*[queue.wait_for_task(t.id) for t in tasks])
    for (status, error), t in zip(statuses, tasks):
        assert status == TaskStatus.DONE
        assert error is None
        assert t.result == t.value * 2

@pytest.mark.asyncio
async def test_many_priorities():
    """Проверяет, что задачи выполняются в порядке убывания приоритета."""
    results = []

    class DummyTask(Task):
        priority: int
        async def execute(self):
            await asyncio.sleep(0.01)
            results.append(self.priority)

    queue = AsyncTaskQueue(max_workers=2)

    # Добавляем задачи с разными приоритетами (10–100)
    for p in range(10, 110, 10):
        await queue.add_task(DummyTask(priority=p))

    await queue.start()

    await asyncio.gather(
        *[queue.wait_for_task(t.task.id) for t in queue.tasks.values()]
    )
    await queue.stop()

    # Проверяем, что приоритеты отработали в порядке убывания
    assert results == sorted(results, reverse=True)


@pytest.mark.asyncio
async def test_concurrent_waits(queue):
    """Проверяет, что можно одновременно ждать несколько задач."""
    class SleepTask(Task):
        delay: float
        result: str = None
        async def execute(self):
            await asyncio.sleep(self.delay)
            self.result = f"done-{self.delay}"

    tasks = [SleepTask(priority=i, delay=i * 0.01) for i in range(5)]
    for t in tasks:
        await queue.add_task(t)

    done = await asyncio.gather(*[queue.wait_for_task(t.id) for t in tasks])
    for status, error in done:
        assert status == TaskStatus.DONE
        assert error is None


@pytest.mark.asyncio
async def test_remove_task_before_start(queue):
    """Проверяет удаление задачи до выполнения."""
    class DummyTask(Task):
        async def execute(self): pass

    task = DummyTask(priority=5)
    await queue.add_task(task)

    await queue.remove_task(task.id)

    with pytest.raises(ValueError):
        await queue.get_task_status(task.id)


@pytest.mark.asyncio
async def test_many_failing_tasks(queue):
    """Проверяет корректную обработку ошибок для множества задач."""
    class FailingTask(Task):
        async def execute(self):
            raise RuntimeError("boom")

    tasks = [FailingTask(priority=i) for i in range(10)]
    for t in tasks:
        await queue.add_task(t)

    results = await asyncio.gather(*[queue.wait_for_task(t.id) for t in tasks])
    for status, error in results:
        assert status == TaskStatus.FAILED
        assert isinstance(error, Exception)


@pytest.mark.asyncio
async def test_stop_queue_gracefully():
    """Проверяет, что stop() корректно завершает очередь даже при активных задачах."""
    class LongTask(Task):
        async def execute(self):
            await asyncio.sleep(10)

    queue = AsyncTaskQueue(max_workers=2)
    await queue.start()

    for _ in range(5):
        await queue.add_task(LongTask(priority=10))

    await asyncio.sleep(0.05)
    await queue.stop()
