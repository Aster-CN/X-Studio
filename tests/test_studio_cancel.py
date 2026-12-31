"""Alt+C cancellation of X Studio console runs and process-tree cleanup."""
from __future__ import annotations

import gc
import queue
import subprocess
import sys
import threading
import time
import unittest

from xlang.proc import RunCancelled, run_clean


class CancelProcessTests(unittest.TestCase):
    def test_cancel_terminates_tree_and_preserves_flushed_output(self) -> None:
        script = (
            "import subprocess,sys,time\n"
            "subprocess.Popen([sys.executable,'-B','-c','import time; time.sleep(30)'])\n"
            "sys.stdout.write('before-cancel'); sys.stdout.flush()\n"
            "sys.stderr.write('err-before-cancel'); sys.stderr.flush()\n"
            "time.sleep(30)\n"
        )
        cancel = threading.Event()
        timer = threading.Timer(0.25, cancel.set)
        timer.start()
        started = time.perf_counter()
        try:
            with self.assertRaises(RunCancelled) as caught:
                run_clean(
                    [sys.executable, "-B", "-c", script],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=30.0,
                    cancel_event=cancel,
                )
            elapsed = time.perf_counter() - started
            self.assertLess(elapsed, 5.0, "cancel waited for a 30s child or grandchild")
            self.assertIn(b"before-cancel", caught.exception.stdout or b"")
            self.assertIn(b"err-before-cancel", caught.exception.stderr or b"")
        finally:
            timer.cancel()

    def test_no_cancel_event_keeps_existing_success_behavior(self) -> None:
        result = run_clean(
            [sys.executable, "-B", "-c", "print('plain-ok')"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=5.0,
            cancel_event=None,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), b"plain-ok")


class StudioCancelTests(unittest.TestCase):
    def _app(self):
        import tkinter as tk
        from xlang import gui as xg

        try:
            app = xg.XStudio()
            app.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        app._closing = True
        return app

    def test_alt_c_action_sets_active_x_console_cancel_event(self) -> None:
        app = None
        try:
            app = self._app()
            event = threading.Event()
            app._busy = True
            app._run_cancel_event = event
            app._action_cancel()
            self.assertTrue(event.is_set())
            self.assertIn("Alt+C", app.output.get("1.0", "end-1c"))
            self.assertTrue(app.bind_all("<Alt-c>"))
            self.assertTrue(app.bind_all("<Alt-C>"))
        finally:
            if app is not None:
                app.destroy()
            gc.collect()

    def test_real_native_infinite_loop_cancels_before_12s_and_keeps_output(self) -> None:
        from xlang import gui as xg
        from xlang.gui import BUILD_DIR, ROOT

        app = None
        built_path = None
        try:
            app = self._app()
            source = (
                "#xiflook<>\n"
                "i = 0\n"
                "while true:\n"
                "    i = i + 1\n"
                "    printif(i)\n"
            )
            event = threading.Event()
            worker = threading.Thread(
                target=app._worker,
                args=(1, "run", source, "cancel-probe.x", str(ROOT), event),
                daemon=True,
            )
            started = time.perf_counter()
            worker.start()
            saw_built = False
            while worker.is_alive() and time.perf_counter() - started < 8.0:
                try:
                    item = app._events.get(timeout=0.05)
                except queue.Empty:
                    continue
                if len(item) == 3 and item[0] == "built":
                    built_path = item[1][0]
                    saw_built = True
                    # 全量套件高负载时，刚创建的进程可能尚未得到调度；
                    # 给首个 printif 留足调度时间，避免把“尚未输出”误判为丢失输出。
                    time.sleep(1.0)
                    event.set()
                    break
            self.assertTrue(saw_built, "native program was not compiled before cancellation")
            worker.join(5.0)
            self.assertFalse(worker.is_alive())
            payloads = []
            while True:
                try:
                    item = app._events.get_nowait()
                except queue.Empty:
                    break
                if len(item) == 3 and item[2] == 1:
                    payloads.append((item[0], item[1]))
            kinds = [kind for kind, _ in payloads]
            self.assertIn("run_cancelled", kinds)
            self.assertNotIn("run_done", kinds)
            self.assertNotIn("run_timeout", kinds)
            payload = dict(payloads)["run_cancelled"]
            self.assertLess(payload[2], 12.0)
            self.assertIn(b"1", payload[0])
            app._handle_event("run_cancelled", payload)
            text = app.output.get("1.0", "end-1c")
            self.assertIn("Alt+C", text)
            self.assertIn("已保留取消前的部分输出", text)
        finally:
            if built_path is not None:
                built_path.unlink(missing_ok=True)
            if app is not None:
                app.destroy()
            gc.collect()


if __name__ == "__main__":
    unittest.main()
