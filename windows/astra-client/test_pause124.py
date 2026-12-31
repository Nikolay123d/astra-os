"""Offline tests of the real generation gate, without initializing the client."""
from pathlib import Path
import sys
import threading
from types import SimpleNamespace
import unittest

BASE = Path(__file__).resolve().parent
if "--stage" in sys.argv:
    BASE = BASE / "out/win1224/release"
sys.path[:0] = [str(BASE), str(BASE / "shared")]
import client

if Path(client.__file__).resolve().parent != BASE:
    raise ImportError("Unexpected client module")


class Job124(unittest.TestCase):
    def setUp(self):
        self.owner = 1
        self.gate = client._Job124()
        self.cancel = threading.Event()
        self.host = SimpleNamespace(active=self.owner, job124=self.gate, cancel=self.cancel, unlocked=True)
        self.events = []
        self.gate.begin(self.owner)

    def pause(self, value, owner=1):
        return client.Client.handle(self.host, dict(op="generation-pause124", owner=owner, paused=value))

    def stop(self):
        return client.Client.handle(self.host, dict(op="stop"))

    def checkpoint(self):
        return self.gate.checkpoint(self.owner, self.cancel, self.events.append)

    def parked_worker(self):
        # A notification, rather than a sleep, proves that the worker reached
        # the checkpoint. Each deadline is shorter than its 15 s periodic wake.
        parked = threading.Event()
        self.finished = threading.Event()
        self.results = []
        self.operations = []

        def notify(paused):
            self.events.append(paused)
            if paused:
                parked.set()

        def work():
            try:
                self.operations.append("generate")
                ok = self.gate.checkpoint(self.owner, self.cancel, notify)
                self.results.append(ok)
                if ok:
                    self.operations.append("save")
            finally:
                self.finished.set()

        worker = threading.Thread(target=work, daemon=True)

        def cleanup():
            self.cancel.set()
            self.gate.finish(self.owner)
            worker.join(2)
            self.assertFalse(worker.is_alive())

        self.assertEqual(self.pause(True), dict(paused=False, pausePending=True))
        worker.start()
        self.addCleanup(cleanup)
        self.assertTrue(parked.wait(3))
        self.assertFalse(self.finished.is_set())
        self.assertEqual(self.operations, ["generate"])

    def test_running_then_cancelled(self):
        self.assertTrue(self.checkpoint())
        self.cancel.set()
        self.assertFalse(self.checkpoint())
        self.assertEqual(self.events, [])

    def test_resume_before_checkpoint(self):
        self.assertEqual(self.pause(True), dict(paused=False, pausePending=True))
        self.assertEqual(self.pause(False), dict(paused=False, pausePending=False))
        self.assertTrue(self.checkpoint())
        self.assertEqual(self.events, [])

    def test_resume_runs_next_operation_once(self):
        self.parked_worker()
        self.assertEqual(self.pause(False), dict(paused=False, pausePending=False))
        self.assertTrue(self.finished.wait(3))
        self.assertEqual(self.events, [True, False])
        self.assertEqual(self.results, [True])
        self.assertEqual(self.operations, ["generate", "save"])
        self.assertTrue(self.checkpoint())
        self.assertEqual(self.events, [True, False])

    def test_stop_wakes_and_aborts(self):
        self.parked_worker()
        self.assertEqual(self.stop(), dict(ok=True))
        self.assertTrue(self.finished.wait(3))
        self.assertTrue(self.cancel.is_set())
        self.assertEqual(self.results, [False])
        self.assertEqual(self.operations, ["generate"])
        self.assertEqual(self.events, [True])
        self.assertIn("error", self.pause(False))

    def test_stop_while_pending(self):
        self.pause(True)
        self.stop()
        self.assertFalse(self.checkpoint())
        self.assertIn("error", self.pause(True))
        self.assertEqual(self.events, [])

    def test_foreign_owner_cannot_unpause_or_finish(self):
        self.parked_worker()
        self.gate.finish(2)
        self.assertIn("error", self.pause(False, owner=2))
        self.assertFalse(self.gate.checkpoint(2, self.cancel, self.events.append))
        self.assertFalse(self.finished.is_set())
        self.assertEqual(self.events, [True])
        self.pause(False)
        self.assertTrue(self.finished.wait(3))
        self.assertEqual(self.results, [True])
        self.assertEqual(self.events, [True, False])

    def test_finish_resets_request_and_rejects_stale_control(self):
        self.parked_worker()
        self.gate.finish(self.owner)
        self.gate.begin(2)
        self.assertTrue(self.finished.wait(3))
        self.assertEqual(self.results, [False])
        self.assertIn("error", self.pause(True, owner=1))
        self.assertTrue(self.gate.checkpoint(2, self.cancel, self.events.append))
        self.assertEqual(self.events, [True])

    def test_control_rejects_ambiguous_types(self):
        # True and 1.0 compare equal to owner 1 in Python.
        for owner in (None, True, 1.0, "1", 2):
            with self.subTest(owner=owner):
                self.assertIn("error", self.pause(True, owner=owner))
        for value in (None, 1, 0, "true", [], {}):
            with self.subTest(value=value):
                self.assertIn("error", self.pause(value))
        self.assertTrue(self.checkpoint())
        self.assertEqual(self.events, [])


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
