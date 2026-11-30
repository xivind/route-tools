"""One background job at a time, with progress the page can poll."""
import logging
import threading
from dataclasses import dataclass
from typing import Callable


@dataclass
class JobStatus:
    kind: str
    stage: str
    done: int = 0
    total: int | None = None
    label: str = ""
    finished: bool = False
    error: BaseException | None = None
    result: object = None


class JobRunner:
    def __init__(self):
        self.status: JobStatus | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def busy(self) -> bool:
        with self._lock:
            return self.status is not None and not self.status.finished

    def start(self, kind: str, stage: str,
              work: Callable[[Callable[[int, int | None, str], None]], object]) -> bool:
        with self._lock:
            if self.status is not None and not self.status.finished:
                return False
            self.status = JobStatus(kind=kind, stage=stage)

        def progress(done, total, label):
            with self._lock:
                self.status.done = done
                self.status.total = total
                self.status.label = label

        def run():
            try:
                result = work(progress)
            except BaseException as exc:
                logging.exception("Background job failed")
                with self._lock:
                    self.status.error = exc
            else:
                with self._lock:
                    self.status.result = result
            finally:
                with self._lock:
                    self.status.finished = True

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()
        return True

    def take_finished(self):
        with self._lock:
            if self.status is None or not self.status.finished:
                return None
            status = self.status
            self.status = None
            self._thread = None
            return status

    def join(self, timeout: float = 10) -> None:
        thread = self._thread
        if thread is not None:
            thread.join(timeout)
