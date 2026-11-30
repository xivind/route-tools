import sys
import threading
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from web import jobs


class JobRunnerTests(unittest.TestCase):
    def test_runs_work_and_reports_progress_and_result(self):
        runner = jobs.JobRunner()

        def work(progress):
            progress(1, 2, "first")
            return "done"

        self.assertTrue(runner.start("fetch", "Fetching from Strava", work))
        runner.join()
        status = runner.take_finished()
        self.assertEqual((status.done, status.total, status.label, status.result), (1, 2, "first", "done"))
        self.assertIsNone(runner.status)

    def test_second_job_is_refused(self):
        runner = jobs.JobRunner()
        gate = threading.Event()
        runner.start("wheel", "Making wheel", lambda progress: gate.wait(5))
        self.assertTrue(runner.busy())
        self.assertFalse(runner.start("fetch", "Fetching from Strava", lambda progress: None))
        gate.set()
        runner.join()
        self.assertFalse(runner.busy())

    def test_error_is_kept_and_frees_the_runner(self):
        runner = jobs.JobRunner()

        def work(progress):
            raise ValueError("boom")

        with self.assertLogs(level="ERROR"):
            runner.start("wheel", "Making wheel", work)
            runner.join()
        status = runner.take_finished()
        self.assertIsInstance(status.error, ValueError)
        self.assertTrue(runner.start("wheel", "Making wheel", lambda progress: None))


if __name__ == "__main__":
    unittest.main()
