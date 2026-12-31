"""Fast tests. They need numpy but no models, mic or LM Studio."""
import contextlib
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from importlib.machinery import SourceFileLoader
from unittest import mock

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "sesh-recap")
d = SourceFileLoader("sesh_recap", SCRIPT).load_module()
RATE = 16000


def quiet(f, *args):
    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        return f(*args)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        for name, value in (("CONFIG", f"{self.dir}/conf/config.toml"), ("PROMPT", f"{HERE}/prompt.txt")):
            p = mock.patch.object(d, name, value)
            p.start()
            self.addCleanup(p.stop)
        d.SETTINGS.clear()
        d.SETTINGS.update(folder=self.dir, speakers=("Me", "Therapist"), whisper="w", summary_model="chat", prompt=d.PROMPT)

    def write(self, name, text="x"):
        path = os.path.join(self.dir, name)
        with open(path, "w") as f:
            f.write(text)
        return path


class Settings(Base):
    def test_round_trip_with_odd_characters(self):
        d.write_settings('/tmp/a "b" \\ é', "w", "", "Zoë", 'Dr. "K"')
        d.load_settings()
        self.assertEqual(d.SETTINGS["folder"], '/tmp/a "b" \\ é')
        self.assertEqual(d.SETTINGS["speakers"], ("Zoë", 'Dr. "K"'))
        self.assertEqual(d.SETTINGS["prompt"], d.PROMPT)

    def test_problems_are_explained(self):
        with self.assertRaisesRegex(SystemExit, "sesh-recap setup"):
            d.load_settings()
        os.makedirs(os.path.dirname(d.CONFIG))
        for text, message in (('folder = "x"', "Missing setting 'me'"), ("folder = ", "Mistake in")):
            with open(d.CONFIG, "w") as f:
                f.write(text)
            with self.assertRaisesRegex(SystemExit, message):
                d.load_settings()


class Files(Base):
    def test_never_overwrites(self):
        self.write("a.txt")
        self.write("a-2.txt")
        self.assertEqual(d.unique(f"{self.dir}/a", ".txt"), f"{self.dir}/a-3.txt")

    def test_newest_is_by_session_then_by_attempt(self):
        redo = "2026-01-02_10-00-00-2.txt"
        for i, name in enumerate(["2026-01-02_10-00-00.txt", redo, "2026-01-01_10-00-00.txt", "notes.txt"]):
            os.utime(self.write(name), (i, i))
        self.assertEqual(os.path.basename(d.newest(".txt", "transcripts")), redo)

    def test_last_prefers_summary(self):
        self.write("2026-01-01_10-00-00.txt")
        summary = self.write("2026-01-01_10-00-00.summary.md")
        with mock.patch.object(d.subprocess, "run") as run:
            quiet(d.last)
        self.assertEqual(run.call_args[0][0], ["open", summary])


class Transcripts(Base):
    def test_phrases_split_at_pauses_and_drop_near_silence(self):
        audio = np.zeros(RATE * 6, np.float32)
        audio[:RATE * 2] = 0.1
        words = [dict(start=0.0, end=0.5, word=" Hi"), dict(start=0.6, end=1.0, word=" there."),
                 dict(start=1.9, end=2.0, word=" Yes."), dict(start=5.0, end=5.5, word=" Thank you.")]
        self.assertEqual(d.to_phrases(words, audio, "Me"), [(0.0, "Me", "Hi there."), (1.9, "Me", "Yes.")])

    def test_echoed_words_are_dropped(self):
        mic = np.full(RATE * 3, 0.1, np.float32)
        cleaned = mic.copy()
        cleaned[:RATE] *= 0.1             # nearly all removed: echo
        cleaned[RATE:RATE * 2] *= 0.6     # partly removed: echo only if the call has the same word
        words = [dict(start=0.0, end=0.9, word=" gone"), dict(start=1.0, end=1.4, word=" Same,"),
                 dict(start=1.5, end=1.9, word=" mine"), dict(start=2.0, end=2.9, word=" kept")]
        kept = d.drop_echoed_words(words, cleaned, mic, [dict(start=1.2, end=1.5, word=" same")])
        self.assertEqual([w["word"] for w in kept], [" mine", " kept"])


class Echo(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        n = RATE * 40
        t = np.arange(n) / RATE
        self.me = (rng.normal(0, 0.05, n) * (np.sin(t) > 0.3)).astype(np.float32)
        self.call = (rng.normal(0, 0.05, n) * (np.sin(t) < -0.3)).astype(np.float32)
        self.hiss = rng.normal(0, 0.0005, n).astype(np.float32)

    def test_headphones_are_left_alone(self):
        self.assertIsNone(d.remove_echo(self.me + self.hiss, self.call))
        self.assertIsNone(d.remove_echo(self.me + self.hiss, np.zeros_like(self.call)))

    def test_echo_is_removed_and_my_voice_kept(self):
        echo = 0.8 * np.roll(self.call, 700) + 0.3 * np.roll(self.call, 1500)
        out = d.remove_echo(self.me + echo + self.hiss, self.call)
        only_echo, only_me = (echo != 0) & (self.me == 0), (self.me != 0) & (echo == 0)
        power = lambda x: float((x ** 2).mean())
        self.assertLess(power(out[only_echo]), 0.05 * power(echo[only_echo]))
        self.assertAlmostEqual(power(out[only_me]) / power(self.me[only_me]), 1, delta=0.1)


class Summaries(Base):
    TRANSCRIPT = "[00:00] Me: I \\1 cannot {me} do it.\n[00:05] Therapist: Okay.\n"

    def test_prompt_uses_names_and_exact_transcript(self):
        d.SETTINGS["speakers"] = ("Sam", "Dr. K")
        system, user = (m["content"] for m in d.build_messages(self.TRANSCRIPT))
        self.assertIn('"Sam" (the client) and "Dr. K" (the therapist)', system)
        self.assertNotIn("{me}", system)
        self.assertIn(f"<transcript>\n{self.TRANSCRIPT.strip()}\n</transcript>", user)

    def test_bad_prompt_is_explained(self):
        d.SETTINGS["prompt"] = self.write("p.txt", "Summarize this.")
        with self.assertRaisesRegex(SystemExit, "SYSTEM PROMPT"):
            d.build_messages("x")

    def run_with_fake_lm_studio(self, loaded=(), finish="stop", size=1000):
        """Returns (lms commands used, request body or None)."""
        seen = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200)
                self.end_headers()
                for part, end in (("## Over", None), ("view", None), ("", finish)):
                    event = {"choices": [{"delta": {"content": part}, "finish_reason": end}]}
                    self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
                self.wfile.write(b"data: [DONE]\n\n")

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        calls = []

        def run(args, **kwargs):
            calls.append(" ".join(args[1:3] if args[1] == "server" else args[1:2]))
            out = {"ls": [{"modelKey": "chat", "type": "llm", "maxContextLength": 100000, "sizeBytes": size}],
                   "ps": list(loaded), "server status": {"running": "server start" in calls, "port": server.server_port}}
            return subprocess.CompletedProcess(args, 0, json.dumps(out.get(calls[-1])), "")

        transcript = self.write("2026-01-01_10-00-00.txt", self.TRANSCRIPT)
        with mock.patch.object(d, "LMS", SCRIPT), mock.patch.object(d.subprocess, "run", run):
            try:
                quiet(d.summarize, transcript)
            finally:
                self.calls = calls
        return calls, seen

    def test_loads_summarizes_and_cleans_up(self):
        calls, body = self.run_with_fake_lm_studio()
        self.assertEqual(calls[-2:], ["unload", "server stop"])
        self.assertTrue(body["stream"], "non-streamed replies end up in LM Studio's logs")
        with open(f"{self.dir}/2026-01-01_10-00-00.summary.md") as f:
            self.assertEqual(f.read(), "## Overview\n")

    def test_a_model_you_loaded_stays_loaded(self):
        calls, body = self.run_with_fake_lm_studio(loaded=[{"modelKey": "chat", "contextLength": 50000, "identifier": "mine"}])
        self.assertEqual(body["model"], "mine")
        self.assertNotIn("load", calls)
        self.assertNotIn("unload", calls)

    def test_cut_off_summary_is_not_saved_but_still_cleans_up(self):
        with self.assertRaisesRegex(SystemExit, "incomplete"):
            self.run_with_fake_lm_studio(finish="length")
        self.assertIn("unload", self.calls)
        self.assertFalse(os.path.exists(f"{self.dir}/2026-01-01_10-00-00.summary.md"))

    def test_missing_model_is_explained(self):
        d.SETTINGS["summary_model"] = "cha"
        with self.assertRaisesRegex(SystemExit, "Available: chat"):
            self.run_with_fake_lm_studio()


class Setup(Base):
    def run_setup(self, answers, memory=64, models=None, get=None):
        answers = iter(answers)
        d.SETTINGS.clear()
        with mock.patch("builtins.input", lambda _: next(answers)), mock.patch.object(sys, "stdin", mock.Mock(isatty=lambda: True)), \
                mock.patch.object(d, "checks", lambda: [(True, "ok", "")]), mock.patch.object(d, "memory_gb", lambda: memory), \
                mock.patch.object(d, "find_whisper", lambda name, download=True: "/found"), \
                mock.patch.object(d, "LMS", "/none" if models is None else SCRIPT), mock.patch.object(d, "chat_models", lambda: dict(models or {})), \
                mock.patch.object(d, "lm_studio_whispers", lambda: ["me/whisper-mine"]), \
                mock.patch.object(d.shutil, "disk_usage", lambda p: mock.Mock(free=500e9)), \
                mock.patch.object(d.subprocess, "run", get or mock.Mock(side_effect=AssertionError("unexpected download"))):
            quiet(d.setup)
        return d.SETTINGS

    def test_all_defaults(self):
        models = {"huge": {"sizeBytes": 60 * 2**30}, "small": {"sizeBytes": 4 * 2**30}}
        s = self.run_setup([self.dir, "", "", "n"], models=models)
        self.assertEqual((s["whisper"], s["summary_model"]), (d.WHISPER_MODELS[0][0], "small"))

    def test_small_mac_without_lm_studio(self):
        s = self.run_setup([self.dir, "", "n"], memory=8)
        self.assertEqual((s["whisper"], s["summary_model"]), (d.WHISPER_MODELS[1][0], ""))

    def test_downloads_the_suggested_summary_model(self):
        for memory, name in ((64, "gemma-4-26b-a4b-it"), (36, "google/gemma-4-26b-a4b"), (16, "google/gemma-4-12b"), (8, "google/gemma-4-e2b")):
            models, asked = {}, []

            def get(args, **kwargs):
                asked.append(args[1:])
                models[name] = {"sizeBytes": 2**30}
                return mock.Mock(returncode=0)
            s = self.run_setup([self.dir, "", "", "n"], memory, models, get)
            self.assertEqual(s["summary_model"], name)
            self.assertEqual((len(asked), asked[0][0], asked[0][2]), (1, "get", "--yes"))
            os.remove(d.CONFIG)

    def test_failed_download_turns_summaries_off(self):
        s = self.run_setup([self.dir, "", "", "n"], models={}, get=lambda *a, **k: mock.Mock(returncode=1))
        self.assertEqual(s["summary_model"], "")

    def test_whisper_from_lm_studio_or_typed_in(self):
        self.assertEqual(self.run_setup([self.dir, "3", "n"])["whisper"], "me/whisper-mine")
        self.assertEqual(self.run_setup(["", "4", "", "other/whisper", "n"])["whisper"], "other/whisper")

    def test_running_again_keeps_choices(self):
        d.write_settings(self.dir, "my/whisper", "", "Sam", "Dr. K", "/my/prompt.txt")
        s = self.run_setup(["", "", "n"])
        self.assertEqual((s["whisper"], s["speakers"], s["prompt"]), ("my/whisper", ("Sam", "Dr. K"), "/my/prompt.txt"))

    def test_unreadable_settings_are_kept_as_backup(self):
        os.makedirs(os.path.dirname(d.CONFIG))
        with open(d.CONFIG, "w") as f:
            f.write("old = 1")
        self.run_setup([self.dir, "", "n"])
        self.assertTrue(os.path.exists(d.CONFIG + ".old"))


class CommandLine(unittest.TestCase):
    def run_cli(self, *args):
        with tempfile.TemporaryDirectory() as home:
            return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL, env={**os.environ, "HOME": home})

    def test_version_help_and_errors(self):
        self.assertEqual(self.run_cli("--version").stdout.strip(), f"sesh-recap {d.VERSION}")
        with open(f"{HERE}/CHANGELOG.md") as f:
            self.assertIn(f"## {d.VERSION}", f.read())
        self.assertIn("record", self.run_cli().stdout)
        self.assertEqual(self.run_cli("nonsense").returncode, 2)
        r = self.run_cli("record")
        self.assertEqual((r.returncode, "sesh-recap setup" in r.stderr), (1, True))
        self.assertIn("run it in a terminal", self.run_cli("setup").stderr)


if __name__ == "__main__":
    unittest.main()
