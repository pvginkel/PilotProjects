"""tools/pilot.py, run as the brain runs it, on a copy of an invented project folder
(tests/fixtures/tree, shaped as PilotApp's docs/projection.md has the store's tree)."""

import contextlib
import fcntl
import importlib.util
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

import pilot_dsl as dsl

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "pilot.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "tree"

STORAGE = "4a8c2e19-7b3f-4d05-a6e1-9f2b8c4d0e63"
OLD = "9c1d4f7a-2e8b-4a36-b5c0-3e7f1a9d6b82"
KEY = "b2e7a3c9-6d14-4f8e-9a2b-5c0d8e1f7a46"
IMPORTER = "e6f0b9d3-1c7a-4e25-8d3f-7a9b2c6e0d18"
NOTES = "3b9e6a14-8f2c-4d7b-a1e5-0c4f9b2d8e75"
CARD_WAIT = "5d2a8f61-9c3e-4b17-a4d8-1e6f0b3c9a52"
LOOKED = "a7c3e9f2-4b18-4d6a-9e05-3f8b1d2c7a96"
BACKSTOP = "f3b6d0a8-7e21-4c5f-b9a4-6d2c8e0f1b37"
NEXT = "d4f8b2a6-3e9c-4b71-8a05-6c1e7f3d9b20"

LINES = {
    1: "1 · opening · Recipe box · done 2026-10-10T08:05:00Z (turn_ended)"
    " · items/1-recipe-box.md · 0e5b7c21-3a9d-4f62-8b14-6c2e9d0a7f31",
    2: "2 · decision · Storage format · done 2026-10-12T09:40:00Z (answered by dana)"
    f" · step t1 · items/2-storage-format.md · {STORAGE}",
    3: f"3 · question · Old recipes · open · step t2 · items/3-old-recipes.md · {OLD}",
    4: "4 · action · Put the backup key in the vault · open · for dana · urgent"
    f" · items/4-put-the-backup-key-in-the-vault.md · {KEY}",
    5: f"5 · work · Write the importer · open · running · step t2 · no document · {IMPORTER}",
    6: f"6 · document · Import notes · open · inbox/6-import-notes.md · {NOTES}",
    7: "7 · card_wait · The importer's card is done · open · step t2 · on RB-14 for Done, Won't fix"
    f" · 2 firings, 1 pending · no document · {CARD_WAIT}",
    8: "8 · timed_wait · Look at the import again · done 2026-10-16T09:05:00Z (marked by agent)"
    " · step t2 · due 2026-10-16T09:00:00Z · 1 firing"
    f" · note: Read RB-14 at 09:04: In Review; the importer goes on · no document · {LOOKED}",
    9: "9 · timed_wait · Backstop for the importer's card · open · step t2"
    f" · due 2026-10-29T09:00:00Z · no firings · no document · {BACKSTOP}",
    10: f"10 · work · Deciding what is next · open · running · no document · {NEXT}",
}
# The fixture's work item's run, as `items show` prints it under the item's line.
RUN_LINE = (
    "run · repo dana/RecipeBox · environment dana-recipebox-4c7e21 · cwd /work/RecipeBox"
    " · model opus · reasoning_effort xhigh · session claude-1"
)
# The same run's line from a row rendered before PilotApp put the run's cwd on it: no cwd named.
RUN_LINE_WITHOUT_CWD = RUN_LINE.replace(" · cwd /work/RecipeBox", "")
# The fixture's worker's run's brief, its file's line, then its text as `items show --brief` prints
# it under that line.
BRIEF_PATH = "briefs/5-write-the-importer.md"
BRIEF_LINE = f"brief: {BRIEF_PATH}"
BRIEF_TEXT = (
    "    Write the importer for the old recipe files.\n"
    "    \n"
    "    Read every file under `old/` and keep the newer of two copies of a recipe. Store each one\n"
    "    as Markdown, as item 2 decided; the years that come over are still open (item 3, Q1).\n"
)
# The keys PilotApp put on a work item's row after its run's: a row rendered before has none.
LATER_RUN_KEYS = ("state", "session_kind", "brief")


def canonical(plan: dict) -> str:
    return json.dumps(plan, indent=2, ensure_ascii=False) + "\n"


def pilot_module():
    spec = importlib.util.spec_from_file_location("pilot", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PilotCase(unittest.TestCase):
    def setUp(self) -> None:
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tree = Path(work.name) / "Projects"
        shutil.copytree(FIXTURE, self.tree)
        self.folder = self.tree / "recipe-box"
        self.plan_path = self.folder / "plan.json"
        self.fixture_plan = json.loads(self.plan_path.read_text())

    def environment(self, **overrides: str | None) -> dict[str, str]:
        environment = {
            **os.environ,
            "PILOT_PROJECT": str(self.folder),
            **overrides,
        }
        return {name: value for name, value in environment.items() if value is not None}

    def command(self, *args: str) -> list[str]:
        return [sys.executable, str(SCRIPT), *args]

    def pilot(self, *args: str, stdin: str = "", **environment: str | None):
        return subprocess.run(
            self.command(*args),
            check=False,
            cwd=ROOT,
            env=self.environment(**environment),
            input=stdin,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def files(self) -> dict[str, bytes]:
        return {
            path.relative_to(self.tree).as_posix(): path.read_bytes()
            for path in sorted(self.tree.rglob("*"))
            if path.is_file()
        }

    def plan(self) -> dict:
        return json.loads(self.plan_path.read_text())

    def assert_refused(self, *args: str, says: tuple[str, ...], stdin: str = "") -> None:
        before = self.files()
        completed = self.pilot(*args, stdin=stdin)
        self.assertEqual(completed.returncode, 2, completed)
        self.assertEqual(completed.stdout, "")
        for words in says:
            self.assertIn(words, completed.stderr)
        self.assertEqual(self.files(), before)

    def assert_written(self, completed: subprocess.CompletedProcess) -> None:
        """Exit 0, and the plan canonical."""
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stderr, "")
        self.assertEqual(self.plan_path.read_text(), canonical(self.plan()))

    def put_plan(self, plan: dict) -> None:
        self.plan_path.write_text(canonical(plan))


class TestTheFrame(PilotCase):
    def test_the_project_folder_is_pilot_project(self) -> None:
        completed = self.pilot("items", "list", "--kind", "work")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, LINES[5] + "\n")

    def test_project_names_the_folder_over_pilot_project(self) -> None:
        completed = self.pilot(
            "--project",
            str(self.folder),
            "items",
            "list",
            "--kind",
            "work",
            PILOT_PROJECT=str(self.tree / "soup-club"),
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, LINES[5] + "\n")

    def test_project_reads_a_folder_where_no_pilot_project_names_one(self) -> None:
        completed = self.pilot(
            "--project", str(self.folder), "items", "list", "--kind", "work", PILOT_PROJECT=None
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, LINES[5] + "\n")

    def test_with_no_project_folder_a_verb_is_refused(self) -> None:
        completed = self.pilot("plan", "task", "list", PILOT_PROJECT=None)

        self.assertEqual(completed.returncode, 2)
        self.assertIn("--project", completed.stderr)
        self.assertIn("$PILOT_PROJECT", completed.stderr)

    def test_a_project_folder_that_is_not_there_is_refused(self) -> None:
        completed = self.pilot("plan", "task", "list", PILOT_PROJECT=str(self.tree / "soup-club"))

        self.assertEqual(completed.returncode, 2)
        self.assertIn(f"--project: {self.tree / 'soup-club'} is no folder", completed.stderr)

    def test_a_usage_error_exits_2_naming_the_flag_and_writes_nothing(self) -> None:
        for args, flag in (
            (("plan", "task", "add", "--id", "t4"), "--title"),
            (
                ("plan", "task", "add", "--id", "t4", "--title", "Bake", "--status", "later"),
                "--status",
            ),
            (
                (
                    "plan",
                    "task",
                    "add",
                    "--id",
                    "t4",
                    "--title",
                    "Bake",
                    "--before",
                    "t1",
                    "--after",
                    "t2",
                ),
                "--after",
            ),
            (("plan", "set", "--ticket", "RB-1", "--no-ticket"), "--no-ticket"),
            (("items", "list", "--waiting"), "--waiting"),
            (("items", "get", "120a"), "<seq>"),
        ):
            with self.subTest(args=args):
                self.assert_refused(*args, says=(flag,))

    def test_a_task_status_is_one_of_the_closed_list_reference_json_holds(self) -> None:
        reference = json.loads((FIXTURE / "reference.json").read_text())

        self.assertEqual(list(pilot_module().TASK_STATUSES), reference["task_statuses"])

    def test_the_help_is_every_verb_s_usage_rendered_from_the_one_parser(self) -> None:
        completed = self.pilot("--help")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, pilot_module().usage_text() + "\n")
        usages = [line for line in completed.stdout.splitlines() if line.startswith("pilot.py ")]
        self.assertEqual(
            usages,
            [
                "pilot.py [--project <folder>] <verb> …",
                "pilot.py answer <file> <block id> --value <text> [--note <text>|-]",
                "pilot.py done <file> <block id> [--note <text>|-]",
                (
                    "pilot.py defer <file> <block id> --to <task id|plan> --summary <line>"
                    " [--content <text>|-] [--note <text>]"
                ),
                "pilot.py items list [--open] [--kind <code>]",
                "pilot.py items show <id|path|seq> [--brief]",
                "pilot.py items get <seq>",
                (
                    "pilot.py plan task add [--id <task id>] --title <text>"
                    " [--status pending|in_progress|done] [--before <task id>|--after <task id>]"
                ),
                "pilot.py plan task set <task id> [--title <text>] [--status pending|in_progress|done]",
                "pilot.py plan task remove <task id>",
                "pilot.py plan task move <task id> --before <task id>|--after <task id>",
                "pilot.py plan task list",
                (
                    "pilot.py plan note add [--task <task id>] --summary <line>"
                    " [--ref <item id>/<block id>]... <text>|-"
                ),
                "pilot.py plan note strike <note id>",
                "pilot.py plan note list [--task <task id>]",
                "pilot.py plan set [--ticket <ticket>|--no-ticket] [--repo <owner/Name>|--no-repo]",
            ],
        )
        for usage in usages[1:]:
            with self.subTest(usage=usage):
                verb = usage.removeprefix("pilot.py ").split(" <")[0].split(" [")[0].split(" --")[0]
                helped = self.pilot(*verb.split(), "--help")
                self.assertEqual(helped.stdout.splitlines()[0], f"usage: {usage}")


class TestTheWrite(PilotCase):
    def test_a_write_replaces_the_file_whole_keeping_its_mode(self) -> None:
        self.plan_path.chmod(0o640)
        inode = self.plan_path.stat().st_ino
        names = sorted(path.name for path in self.folder.iterdir())

        self.assert_written(self.pilot("plan", "task", "add", "--id", "t4", "--title", "Bake"))

        self.assertNotEqual(self.plan_path.stat().st_ino, inode)
        self.assertEqual(self.plan_path.stat().st_mode & 0o7777, 0o640)
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()), names)

    def test_a_writer_waits_for_the_lock_on_the_project_folder(self) -> None:
        held = os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, held)
        fcntl.flock(held, fcntl.LOCK_EX)
        before = self.plan_path.read_bytes()
        writer = subprocess.Popen(
            self.command("plan", "task", "add", "--id", "t4", "--title", "Bake"),
            cwd=ROOT,
            env=self.environment(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(writer.kill)
        time.sleep(1)

        self.assertIsNone(writer.poll())
        self.assertEqual(self.plan_path.read_bytes(), before)

        fcntl.flock(held, fcntl.LOCK_UN)
        _, stderr = writer.communicate(timeout=30)
        self.assertEqual(writer.returncode, 0, stderr)
        self.assertEqual([task["id"] for task in self.plan()["tasks"]], ["t1", "t2", "t3", "t4"])

    def test_writers_on_one_folder_never_interleave(self) -> None:
        writers = [
            subprocess.Popen(
                self.command("plan", "task", "add", "--id", f"w{number}", "--title", "Bake"),
                cwd=ROOT,
                env=self.environment(),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            for number in range(8)
        ]
        for writer in writers:
            self.assertEqual(writer.wait(timeout=60), 0)

        self.assertEqual(
            sorted(task["id"] for task in self.plan()["tasks"]),
            ["t1", "t2", "t3", *(f"w{number}" for number in range(8))],
        )


class TestNoCheck(PilotCase):
    def test_a_writing_verb_prints_what_it_did_and_opens_no_connection(self) -> None:
        module = pilot_module()
        for argv, printed in (
            (
                ["plan", "task", "set", "t3", "--status", "in_progress"],
                "task t3: Publish the card view (in_progress)\n",
            ),
            (
                ["answer", "items/3-old-recipes.md", "Q2", "--value", "Yes"],
                "block Q2 of items/3-old-recipes.md answered: Yes\n",
            ),
        ):
            with self.subTest(argv=argv):
                stdout = io.StringIO()
                with (
                    mock.patch.dict(os.environ, self.environment()),
                    mock.patch.object(
                        socket.socket, "connect", side_effect=AssertionError("a connection")
                    ),
                    contextlib.redirect_stdout(stdout),
                ):
                    code = module.main(argv)
                self.assertEqual((code, stdout.getvalue()), (0, printed))


class TestItems(PilotCase):
    def test_list_prints_each_item_of_the_timeline_on_one_line(self) -> None:
        completed = self.pilot("items", "list")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, "".join(f"{line}\n" for line in LINES.values()))

    def test_list_open_and_kind(self) -> None:
        for args, seqs in (
            (("--open",), [3, 4, 5, 6, 7, 9, 10]),
            (("--kind", "decision"), [2]),
            (("--kind", "work"), [5]),
            (("--kind", "work", "--open"), [5]),
            (("--kind", "card_wait"), [7]),
            (("--kind", "timed_wait", "--open"), [9]),
            (("--kind", "decision", "--open"), []),
            (("--kind", "question", "--open"), [3]),
            (("--kind", "archive_question"), []),
        ):
            with self.subTest(args=args):
                completed = self.pilot("items", "list", *args)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(
                    completed.stdout, "".join(f"{LINES[seq]}\n" for seq in seqs) or "no items\n"
                )

    def test_list_refuses_a_kind_reference_json_has_not(self) -> None:
        self.assert_refused(
            "items", "list", "--kind", "recipe", says=("--kind: `recipe` is no item kind", "work")
        )

    def test_list_refuses_a_kind_with_no_reference_json_in_the_file_s_name(self) -> None:
        (self.folder.parent / "reference.json").unlink()

        self.assert_refused(
            "items", "list", "--kind", "work", says=("refused: reference.json: no reference.json",)
        )

    def test_show_prints_the_item_s_line_and_its_blocks_with_their_answer_lines(self) -> None:
        for named in (
            OLD,
            "items/3-old-recipes.md",
            str(self.folder / "items" / "3-old-recipes.md"),
        ):
            with self.subTest(named=named):
                completed = self.pilot("items", "show", named)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(
                    completed.stdout,
                    f"{LINES[3]}\n"
                    "summary: Which old recipes come over\n"
                    "Q1 · question · Years\n"
                    "    answer: deferred\n"
                    "    by: agent\n"
                    "    at: 2026-10-13T08:00:00Z\n"
                    "    to: t2\n"
                    "    note: Asked again once the importer reads the old files.\n"
                    "Q2 · question · Photos\n"
                    "    no answer\n",
                )

    def test_show_reads_the_document_as_it_stands(self) -> None:
        document = self.folder / "inbox" / "6-import-notes.md"
        document.write_text(
            document.read_text().replace(
                "  - Keep the newer\n",
                "  - Keep the newer\nanswer: Merge both\nby: dana\n"
                "note: |\n  Both folders.\n  Old first.\n",
            )
        )

        completed = self.pilot("items", "show", NOTES)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            f"{LINES[6]}\n"
            "summary: Where the old files are\n"
            "D1 · decision\n"
            "    answer: Merge both\n"
            "    by: dana\n"
            "    note: |\n"
            "      Both folders.\n"
            "      Old first.\n",
        )

    def test_show_a_work_item_prints_its_run_on_a_line_under_its_line(self) -> None:
        completed = self.pilot("items", "show", IMPORTER)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, f"{LINES[5]}\n{RUN_LINE}\n{BRIEF_LINE}\n")

    def test_show_brief_prints_the_brief_under_its_file_s_line(self) -> None:
        for named in (IMPORTER, "5"):
            with self.subTest(named=named):
                completed = self.pilot("items", "show", named, "--brief")

                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(
                    completed.stdout, f"{LINES[5]}\n{RUN_LINE}\n{BRIEF_LINE}\n{BRIEF_TEXT}"
                )

    def test_a_later_run_shows_the_brief_its_conversation_s_first_run_was_given(self) -> None:
        """A continuation's row names its conversation's first run's file,
        which `show` reads as it reads a run's own."""
        self.put_row(
            NEXT,
            {"title": "Write the importer", "session_kind": "work", "brief": BRIEF_PATH},
        )

        completed = self.pilot("items", "show", NEXT, "--brief")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout.splitlines(keepends=True)[2:],
            [f"{BRIEF_LINE}\n", *BRIEF_TEXT.splitlines(keepends=True)],
        )

    def test_show_brief_names_a_brief_file_that_is_not_on_disk(self) -> None:
        (self.folder / BRIEF_PATH).unlink()

        completed = self.pilot("items", "show", IMPORTER, "--brief")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            f"{LINES[5]}\n{RUN_LINE}\n{BRIEF_LINE}\nits brief {BRIEF_PATH} is not on disk\n",
        )

    def test_show_brief_is_refused_an_item_whose_row_names_no_brief_file(self) -> None:
        """A job of Pilot's, an item that is no work item, and a worker's run
        rendered before PilotApp named its brief."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        del next(item for item in timeline["items"] if item["id"] == IMPORTER)["brief"]
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")
        for named, seq in ((NEXT, 10), (OLD, 3), (IMPORTER, 5)):
            with self.subTest(named=named):
                self.assert_refused(
                    "items",
                    "show",
                    named,
                    "--brief",
                    says=(f"--brief: item {seq} names no brief file in timeline.json",),
                )

    def test_an_open_work_item_s_line_carries_its_state_after_open(self) -> None:
        """Each state the record holds, printed as it is; a job's line has
        it too, and a done work item's line none."""
        for state in ("held", "starting", "running", "idle", "stopped", "ended", "failed"):
            with self.subTest(state=state):
                self.put_row(IMPORTER, {"state": state})

                for verb in (("list", "--kind", "work"), ("show", IMPORTER)):
                    completed = self.pilot("items", *verb)
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    self.assertEqual(
                        completed.stdout.splitlines()[0],
                        f"5 · work · Write the importer · open · {state} · step t2 · no document"
                        f" · {IMPORTER}",
                    )
        self.assertIn(f"{LINES[10]}\n", self.pilot("items", "list", "--open").stdout)

        done = {"at": "2026-10-17T11:00:00Z", "cause": "cancelled", "by": "dana"}
        self.put_row(IMPORTER, {"state": "stopped", "done": done})
        completed = self.pilot("items", "list", "--kind", "work")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            "5 · work · Write the importer · done 2026-10-17T11:00:00Z (cancelled by dana)"
            f" · step t2 · no document · {IMPORTER}\n",
        )

    def test_a_tree_rendered_before_the_state_the_kind_and_the_brief_reads_as_before(
        self,
    ) -> None:
        """Rows with none of the three, nor the run's cwd, which came after
        them: no state on a line, `--kind work` keeping every work item since
        none names its kind, no cwd on the run's line and no brief line."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        for item in timeline["items"]:
            for key in (*LATER_RUN_KEYS, "cwd"):
                item.pop(key, None)
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")
        importer = LINES[5].replace(" · running", "")
        job = LINES[10].replace(" · running", "")

        completed = self.pilot("items", "list", "--open", "--kind", "work")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, f"{importer}\n{job}\n")
        completed = self.pilot("items", "show", IMPORTER)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, f"{importer}\n{RUN_LINE_WITHOUT_CWD}\n")

    def test_show_names_each_fact_of_a_run_the_record_holds_none_of(self) -> None:
        """A job, which has no repository and no cwd, before its controller
        session is confirmed, and a job not yet started, the brain's model and
        effort unset, the one row whose six are all null: each fact is on the
        run's line, none where the row has null."""
        for facts, printed in (
            (
                {
                    "repo": None,
                    "environment": "dana-store-9a0b3e",
                    "cwd": None,
                    "session": None,
                    "session_kind": "job",
                    "brief": None,
                },
                (
                    "run · repo none · environment dana-store-9a0b3e · cwd none · model opus"
                    " · reasoning_effort xhigh · session none"
                ),
            ),
            (
                dict.fromkeys(
                    ("repo", "environment", "cwd", "model", "reasoning_effort", "session", "brief")
                ),
                (
                    "run · repo none · environment none · cwd none · model none"
                    " · reasoning_effort none · session none"
                ),
            ),
        ):
            with self.subTest(facts=facts):
                self.put_row(IMPORTER, facts)

                completed = self.pilot("items", "show", IMPORTER)

                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout, f"{LINES[5]}\n{printed}\n")

    def test_show_a_job_s_run_from_the_fixture_names_its_null_cwd_none(self) -> None:
        completed = self.pilot("items", "show", NEXT)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            f"{LINES[10]}\n"
            "run · repo none · environment dana-store-9a0b3e · cwd none · model opus"
            " · reasoning_effort high · session claude-2\n",
        )

    def test_a_run_rendered_before_its_cwd_prints_its_line_without_one(self) -> None:
        """A row with the run's five and no `cwd`, as the store renders every
        row before PilotApp puts it there: the run's line as before, naming
        no cwd, and the rest of `show` as it is."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        del next(item for item in timeline["items"] if item["id"] == IMPORTER)["cwd"]
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

        completed = self.pilot("items", "show", IMPORTER)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, f"{LINES[5]}\n{RUN_LINE_WITHOUT_CWD}\n{BRIEF_LINE}\n")

    def test_show_an_item_with_no_document_and_no_run_prints_its_line(self) -> None:
        """A work item's row rendered before PilotApp put its run on it: its
        line alone, and no error."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        item = next(item for item in timeline["items"] if item["id"] == IMPORTER)
        for key in (
            "repo",
            "environment",
            "cwd",
            "model",
            "reasoning_effort",
            "session",
            *LATER_RUN_KEYS,
        ):
            del item[key]
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

        completed = self.pilot("items", "show", IMPORTER)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, LINES[5].replace(" · running", "") + "\n")

    def put_row(self, item_id: str, fields: dict) -> None:
        """The item's row in timeline.json with these fields set."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        item = next(item for item in timeline["items"] if item["id"] == item_id)
        item.update(fields)
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

    def test_show_a_wait_prints_its_line_and_each_firing_with_the_run_that_took_it(self) -> None:
        for named, printed in (
            (
                CARD_WAIT,
                f"{LINES[7]}\n"
                "firing 1 · 2026-10-15T10:00:05Z · RB-14: In Review → Done at"
                " 2026-10-15T10:00:00Z, by dana · run 8f4c1b27-6e3a-4d90-b5f2-0a7d9c3e1b64\n"
                "firing 2 · 2026-10-15T12:30:00Z · the operator's request (Check now), by dana"
                " · pending\n",
            ),
            (
                LOOKED,
                f"{LINES[8]}\n"
                "firing 1 · 2026-10-16T09:00:04Z · due 2026-10-16T09:00:00Z — fired at its due"
                " time · run c1e8a4d7-2f6b-4a93-8d05-7b3e9f1a6c28\n",
            ),
            (BACKSTOP, f"{LINES[9]}\n"),
        ):
            with self.subTest(named=named):
                completed = self.pilot("items", "show", named)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout, printed)

    def test_a_done_wait_reads_its_note_on_its_line_and_whole_in_show(self) -> None:
        """A note on lines of its own is one line in the item's line, and
        shown as written after the firings; a done wait's firing no run took
        reads so, and a transition the tracker gave no from and no by reads
        without them."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        wait = next(item for item in timeline["items"] if item["id"] == CARD_WAIT)
        wait["done"] = {
            "at": "2026-10-16T10:00:00Z",
            "cause": "marked",
            "by": "agent",
            "note": "Read RB-14 at 09:58: Done.\nStarted t3's card view.",
        }
        wait["firings"][0]["transition"] |= {"from": None, "by": None}
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

        completed = self.pilot("items", "show", CARD_WAIT)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            "7 · card_wait · The importer's card is done · done 2026-10-16T10:00:00Z (marked by"
            " agent) · step t2 · on RB-14 for Done, Won't fix · 2 firings · note: Read RB-14 at"
            f" 09:58: Done. Started t3's card view. · no document · {CARD_WAIT}\n"
            "firing 1 · 2026-10-15T10:00:05Z · RB-14 → Done at 2026-10-15T10:00:00Z"
            " · run 8f4c1b27-6e3a-4d90-b5f2-0a7d9c3e1b64\n"
            "firing 2 · 2026-10-15T12:30:00Z · the operator's request (Check now), by dana"
            " · no run\n"
            "note:\n"
            "    Read RB-14 at 09:58: Done.\n"
            "    Started t3's card view.\n",
        )

    def test_a_work_item_pilot_closed_reads_its_reason_on_its_line_and_whole_in_show(
        self,
    ) -> None:
        """Pilot's reason for closing a work item for good is its note, read
        as a wait's is; a work item a person closed has none."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        work = next(item for item in timeline["items"] if item["id"] == IMPORTER)
        work["done"] = {
            "at": "2026-10-17T11:00:00Z",
            "cause": "cancelled",
            "by": "agent",
            "note": "Replaced by the card view.\nThe importer is t3's now.",
        }
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

        completed = self.pilot("items", "show", IMPORTER)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            "5 · work · Write the importer · done 2026-10-17T11:00:00Z (cancelled by agent)"
            " · step t2 · note: Replaced by the card view. The importer is t3's now."
            f" · no document · {IMPORTER}\n"
            f"{RUN_LINE}\n"
            f"{BRIEF_LINE}\n"
            "note:\n"
            "    Replaced by the card view.\n"
            "    The importer is t3's now.\n",
        )

        work["done"] |= {"by": "dana", "note": None}
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")
        completed = self.pilot("items", "list")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn(
            "5 · work · Write the importer · done 2026-10-17T11:00:00Z (cancelled by dana)"
            f" · step t2 · no document · {IMPORTER}\n",
            completed.stdout,
        )

    def test_a_wait_done_by_finish_has_no_note(self) -> None:
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        wait = next(item for item in timeline["items"] if item["id"] == BACKSTOP)
        wait["done"] = {
            "at": "2026-10-20T08:00:00Z",
            "cause": "finished",
            "by": "dana",
            "note": None,
        }
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

        completed = self.pilot("items", "show", BACKSTOP)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            "9 · timed_wait · Backstop for the importer's card · done 2026-10-20T08:00:00Z"
            " (finished by dana) · step t2 · due 2026-10-29T09:00:00Z · no firings · no document"
            f" · {BACKSTOP}\n",
        )

    def pilots_notes(self, item_id: str, notes: list[dict], alert: dict | None = None) -> None:
        """The item's row in timeline.json given Pilot's standing notes and
        alert, as PilotApp's tree renders them (F74.2)."""
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        item = next(item for item in timeline["items"] if item["id"] == item_id)
        item["notes"] = [
            {
                "block": None,
                "text": None,
                "suggested_answer": None,
                "suggested_note": None,
                "offer": None,
                "offer_taken": False,
                **note,
            }
            for note in notes
        ]
        item["alert"] = alert
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

    def test_show_prints_pilot_s_notes_under_their_blocks_and_the_item_s_note_and_alert(
        self,
    ) -> None:
        """The note on the item as a whole and the alert under the item's
        line, and each block's note under the block's answer lines, its
        text whole and its suggestions after it, one on lines of its own
        shown as written; a block with no note shows none."""
        self.pilots_notes(
            OLD,
            [
                {
                    "text": "The 2019 folder holds the scans.\nThey came in last week.",
                    "at": "2026-10-14T09:00:00Z",
                },
                {
                    "block": "Q2",
                    "text": "Dana kept the photos apart.",
                    "suggested_answer": "All of them, photos or not",
                    "suggested_note": "The scans carry the photos.\nNone is lost.",
                    "at": "2026-10-14T09:01:00Z",
                },
            ],
            {
                "text": "Answer the backup key first.\nThe import reads the backup.",
                "awaits": f"{KEY}/A1",
                "at": "2026-10-14T09:02:00Z",
            },
        )

        completed = self.pilot("items", "show", OLD)

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            f"{LINES[3]}\n"
            "summary: Which old recipes come over\n"
            "Pilot's note on the item · 2026-10-14T09:00:00Z\n"
            "    The 2019 folder holds the scans.\n"
            "    They came in last week.\n"
            f"Pilot's alert · 2026-10-14T09:02:00Z · awaits {KEY}/A1\n"
            "    Answer the backup key first.\n"
            "    The import reads the backup.\n"
            "Q1 · question · Years\n"
            "    answer: deferred\n"
            "    by: agent\n"
            "    at: 2026-10-13T08:00:00Z\n"
            "    to: t2\n"
            "    note: Asked again once the importer reads the old files.\n"
            "Q2 · question · Photos\n"
            "    no answer\n"
            "    Pilot's note · 2026-10-14T09:01:00Z\n"
            "        Dana kept the photos apart.\n"
            "        suggested answer: All of them, photos or not\n"
            "        suggested note:\n"
            "            The scans carry the photos.\n"
            "            None is lost.\n",
        )

    def test_show_prints_an_offer_and_whether_it_was_taken(self) -> None:
        """A note may hold no text: an action's suggested note and its offer
        alone; a taken offer reads so."""
        for taken, label in ((False, "offer"), (True, "offer, taken")):
            with self.subTest(taken=taken):
                self.pilots_notes(
                    KEY,
                    [
                        {
                            "block": "A1",
                            "suggested_note": "Opened last night's backup with it.",
                            "offer": "Restore last night's backup to the spare disk",
                            "offer_taken": taken,
                            "at": "2026-10-14T10:00:00Z",
                        }
                    ],
                )

                completed = self.pilot("items", "show", KEY)

                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(
                    completed.stdout,
                    f"{LINES[4]}\n"
                    "A1 · action\n"
                    "    no answer\n"
                    "    Pilot's note · 2026-10-14T10:00:00Z\n"
                    "        suggested note: Opened last night's backup with it.\n"
                    f"        {label}: Restore last night's backup to the spare disk\n",
                )

    def test_show_prints_a_note_whose_block_the_file_does_not_hold_with_its_block(self) -> None:
        """A note stays in show where the file on disk does not hold its
        block, named by its block's local id after the blocks: a file with
        no block of that id, or none on disk."""
        self.pilots_notes(
            NOTES, [{"block": "D2", "text": "Both folders match.", "at": "2026-10-15T08:00:00Z"}]
        )
        note = "Pilot's note on D2 · 2026-10-15T08:00:00Z\n    Both folders match.\n"
        head = f"{LINES[6]}\nsummary: Where the old files are\n"

        on_disk = self.pilot("items", "show", NOTES)
        (self.folder / "inbox" / "6-import-notes.md").unlink()
        off_disk = self.pilot("items", "show", NOTES)

        for completed, printed in (
            (on_disk, f"{head}D1 · decision\n    no answer\n{note}"),
            (off_disk, f"{head}its document inbox/6-import-notes.md is not on disk\n{note}"),
        ):
            with self.subTest(printed=printed):
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout, printed)

    def test_show_prints_no_note_where_none_stands(self) -> None:
        """A prose item with none, its row's `notes` empty and its `alert`
        null, and an item whose row has neither key, print as they did."""
        timeline = json.loads((self.folder / "timeline.json").read_text())
        rows = {item["id"]: item for item in timeline["items"]}
        self.assertEqual((rows[OLD]["notes"], rows[OLD]["alert"]), ([], None))
        self.assertNotIn("notes", rows[IMPORTER])
        for named in (OLD, IMPORTER):
            with self.subTest(named=named):
                completed = self.pilot("items", "show", named)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertNotIn("Pilot's", completed.stdout)

    def test_show_refuses_what_no_item_is(self) -> None:
        for named in ("0b0b0b0b-0000-4000-8000-000000000000", "items/9-soup.md", "handbook.md"):
            with self.subTest(named=named):
                self.assert_refused("items", "show", named, says=("<id|path|seq>: no item",))

    def test_show_takes_the_seq_items_list_prints_as_it_takes_the_id(self) -> None:
        timeline = json.loads((self.folder / "timeline.json").read_text())
        for item in timeline["items"]:
            with self.subTest(seq=item["seq"]):
                by_seq = self.pilot("items", "show", str(item["seq"]))
                by_id = self.pilot("items", "show", item["id"])
                self.assertEqual(by_seq.returncode, 0, by_seq.stderr)
                self.assertEqual(by_seq.stdout, by_id.stdout)
                self.assertTrue(by_seq.stdout.startswith(f"{item['seq']} · "))

    def test_show_refuses_a_seq_no_item_has(self) -> None:
        for seq in ("0", "11"):
            with self.subTest(seq=seq):
                self.assert_refused(
                    "items",
                    "show",
                    seq,
                    says=(f"<id|path|seq>: no item of timeline.json has the seq {seq}",),
                )

    def test_show_takes_only_decimal_digits_as_a_seq(self) -> None:
        # `²` is a digit `int()` cannot read and `+7` a number it can: neither is a seq to `show`,
        # which takes them for an id or a path; the Arabic-Indic `٣٣` is decimal, a seq.
        for named in ("²", "+7"):
            with self.subTest(named=named):
                self.assert_refused(
                    "items",
                    "show",
                    named,
                    says=(
                        f"<id|path|seq>: no item of timeline.json has the id or the path {named}",
                    ),
                )
        self.assert_refused(
            "items", "show", "٣٣", says=("<id|path|seq>: no item of timeline.json has the seq ٣٣",)
        )

    def test_get_prints_the_item_s_fields_as_the_timeline_has_them_by_its_seq(self) -> None:
        timeline = json.loads((self.folder / "timeline.json").read_text())
        for item in timeline["items"]:
            with self.subTest(seq=item["seq"]):
                completed = self.pilot("items", "get", str(item["seq"]))
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(json.loads(completed.stdout), item)
                self.assertEqual(
                    completed.stdout, json.dumps(item, indent=2, ensure_ascii=False) + "\n"
                )

    def test_get_prints_a_work_item_s_cwd_as_the_row_has_it_and_none_without_it(self) -> None:
        """The cwd a worker's run's row names, a job's null, and a row
        rendered before PilotApp put it there, which has no `cwd` key."""
        for seq, cwd in ((5, "/work/RecipeBox"), (10, None)):
            with self.subTest(seq=seq):
                completed = self.pilot("items", "get", str(seq))
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(json.loads(completed.stdout)["cwd"], cwd)
                self.assertIn(f'"cwd": {json.dumps(cwd)},', completed.stdout)

        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        item = next(item for item in timeline["items"] if item["id"] == IMPORTER)
        del item["cwd"]
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

        completed = self.pilot("items", "get", "5")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout), item)
        self.assertNotIn('"cwd"', completed.stdout)

    def test_get_prints_an_item_s_text_unescaped(self) -> None:
        timeline_path = self.folder / "timeline.json"
        timeline = json.loads(timeline_path.read_text())
        item = next(item for item in timeline["items"] if item["id"] == STORAGE)
        item["title"] = "Storage format — crème brûlée’s card"
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

        completed = self.pilot("items", "get", str(item["seq"]))

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn('"title": "Storage format — crème brûlée’s card",', completed.stdout)
        self.assertNotIn("\\u", completed.stdout)

    def test_get_refuses_a_seq_no_item_has(self) -> None:
        for seq in ("0", "11"):
            with self.subTest(seq=seq):
                self.assert_refused(
                    "items",
                    "get",
                    seq,
                    says=(f"<seq>: no item of timeline.json has the seq {seq}",),
                )


class TestPlanTask(PilotCase):
    def test_add_puts_a_pending_task_last(self) -> None:
        completed = self.pilot(
            "plan", "task", "add", "--id", "t4", "--title", "  Crème brûlée cards "
        )

        self.assert_written(completed)
        self.assertTrue(
            completed.stdout.startswith("task t4 added, last: Crème brûlée cards (pending)\n")
        )
        expected = self.fixture_plan
        expected["tasks"].append(
            {"id": "t4", "title": "Crème brûlée cards", "status": "pending", "notes": []}
        )
        expected["highest_task_number"] = 4
        self.assertEqual(self.plan_path.read_text(), canonical(expected))

    def test_add_places_the_task_before_or_after_another_with_its_status(self) -> None:
        for args, order in (
            (("--before", "t1"), ["t4", "t1", "t2", "t3"]),
            (("--after", "t1"), ["t1", "t4", "t2", "t3"]),
            (("--after", "t3"), ["t1", "t2", "t3", "t4"]),
        ):
            with self.subTest(args=args):
                self.put_plan(self.fixture_plan)
                completed = self.pilot(
                    "plan",
                    "task",
                    "add",
                    "--id",
                    "t4",
                    "--title",
                    "Bake",
                    "--status",
                    "done",
                    *args,
                )
                self.assert_written(completed)
                self.assertEqual([task["id"] for task in self.plan()["tasks"]], order)
                self.assertEqual(self.plan()["tasks"][order.index("t4")]["status"], "done")

    def test_add_is_refused_an_id_the_plan_has_a_blank_title_and_a_task_it_has_not(self) -> None:
        for args, says in (
            (("--id", "t2", "--title", "Bake"), "--id: the plan has a task `t2` already"),
            (("--id", " ", "--title", "Bake"), "--id: blank"),
            (("--id", "t4", "--title", " "), "--title: blank"),
            (
                ("--id", "t4", "--title", "Bake", "--before", "t9"),
                "--before: the plan has no task `t9`",
            ),
            (
                ("--id", "t4", "--title", "Bake", "--after", "t9"),
                "--after: the plan has no task `t9`",
            ),
        ):
            with self.subTest(args=args):
                self.assert_refused("plan", "task", "add", *args, says=(says,))

    def test_add_without_an_id_numbers_the_task_past_the_plan_s_highest_removed_ones_counted(
        self,
    ) -> None:
        """t4 to t7 were removed: the next task is t8, the mark moves with
        it, and the task removed after it leaves the mark where it is."""
        self.put_plan({**self.fixture_plan, "highest_task_number": 7})

        completed = self.pilot("plan", "task", "add", "--title", "Bake", "--after", "t1")

        self.assert_written(completed)
        self.assertEqual(completed.stdout, "task t8 added, after t1: Bake (pending)\n")
        self.assertEqual([task["id"] for task in self.plan()["tasks"]], ["t1", "t8", "t2", "t3"])
        self.assertEqual(self.plan()["highest_task_number"], 8)
        self.assertEqual(list(self.plan())[-1], "highest_task_number")

        self.assert_written(self.pilot("plan", "task", "remove", "t8"))
        self.assertEqual(self.plan()["highest_task_number"], 8)
        completed = self.pilot("plan", "task", "add", "--title", "Ice", "--status", "done")

        self.assert_written(completed)
        self.assertEqual(completed.stdout, "task t9 added, last: Ice (done)\n")
        self.assertEqual(self.plan()["highest_task_number"], 9)

    def test_add_without_an_id_takes_a_task_s_number_over_the_mark_and_no_id_of_another_form(
        self,
    ) -> None:
        """A task the mark has not counted yet, `t07` read as 7, and ids that
        carry no `t<k>`, which count for nothing."""
        for ids, mark, issued in (
            (["t07"], 2, "t8"),
            (["t12", "t3"], 4, "t13"),
            (["task-40", "t4a", "T9", "t²", "t"], 2, "t3"),
        ):
            with self.subTest(ids=ids):
                plan = json.loads(canonical(self.fixture_plan))
                plan["highest_task_number"] = mark
                plan["tasks"] = [
                    {"id": task_id, "title": "Bake", "status": "pending", "notes": []}
                    for task_id in ids
                ]
                self.put_plan(plan)

                completed = self.pilot("plan", "task", "add", "--title", "Ice")

                self.assert_written(completed)
                self.assertEqual(completed.stdout, f"task {issued} added, last: Ice (pending)\n")
                self.assertEqual(self.plan()["highest_task_number"], int(issued[1:]))

    def test_add_with_an_id_raises_the_mark_to_its_number_and_never_lowers_it(self) -> None:
        for task_id, mark in (("t9", 9), ("t5", 9), ("bake", 9), ("t010", 10)):
            with self.subTest(task_id=task_id):
                completed = self.pilot("plan", "task", "add", "--id", task_id, "--title", "Bake")

                self.assert_written(completed)
                self.assertEqual(completed.stdout, f"task {task_id} added, last: Bake (pending)\n")
                self.assertEqual(self.plan()["highest_task_number"], mark)

        completed = self.pilot("plan", "task", "add", "--title", "Ice")

        self.assert_written(completed)
        self.assertEqual(completed.stdout, "task t11 added, last: Ice (pending)\n")

    def test_a_plan_without_the_task_mark_is_written_without_it_and_an_add_needs_an_id(
        self,
    ) -> None:
        """A plan.json the server rendered before it kept the task mark, the
        note's mark with it or not: an add with no id is refused, since its
        removed tasks are not known, and every other write leaves the key
        out."""
        for dropped in (("highest_task_number",), ("highest_note_number", "highest_task_number")):
            with self.subTest(dropped=dropped):
                plan = json.loads(canonical(self.fixture_plan))
                for key in dropped:
                    del plan[key]
                self.put_plan(plan)
                kept = [key for key in self.fixture_plan if key not in dropped]

                self.assert_refused(
                    "plan",
                    "task",
                    "add",
                    "--title",
                    "Bake",
                    says=(
                        "--id: plan.json has no `highest_task_number`, which counts the plan's"
                        " removed tasks, so no number past them is known: give the task's id,",
                    ),
                )
                completed = self.pilot("plan", "task", "add", "--id", "t4", "--title", "Bake")

                self.assert_written(completed)
                self.assertEqual(completed.stdout, "task t4 added, last: Bake (pending)\n")
                self.assertEqual(list(self.plan()), kept)
                self.assert_written(self.pilot("plan", "task", "remove", "t4"))
                self.assert_written(
                    self.pilot("plan", "note", "add", "--summary", "Units", "Cups.")
                )
                self.assertEqual(list(self.plan()), kept)
                listed = self.pilot("plan", "task", "list")
                self.assertEqual(listed.returncode, 0, listed.stderr)

    def test_move_places_the_task_before_or_after_another(self) -> None:
        for args, order in (
            (("t3", "--before", "t1"), ["t3", "t1", "t2"]),
            (("t1", "--after", "t2"), ["t2", "t1", "t3"]),
            (("t1", "--after", "t3"), ["t2", "t3", "t1"]),
            (("t3", "--after", "t1"), ["t1", "t3", "t2"]),
            (("t1", "--before", "t3"), ["t2", "t1", "t3"]),
        ):
            with self.subTest(args=args):
                self.put_plan(self.fixture_plan)
                completed = self.pilot("plan", "task", "move", *args)
                self.assert_written(completed)
                title = self.fixture_plan["tasks"][int(args[0][1]) - 1]["title"]
                where = args[1][2:]
                self.assertTrue(
                    completed.stdout.startswith(f"task {args[0]} moved, {where} {args[2]}: {title} (")
                )
                self.assertEqual([task["id"] for task in self.plan()["tasks"]], order)

    def test_move_is_refused_a_task_the_plan_has_not_itself_and_no_place(self) -> None:
        for args, says in (
            (("t9", "--before", "t1"), "<task id>: the plan has no task `t9`"),
            (("t1", "--before", "t9"), "--before: the plan has no task `t9`"),
            (("t1", "--after", "t9"), "--after: the plan has no task `t9`"),
            (("t2", "--before", "t2"), "--before: a task is not placed before itself, `t2`"),
            (("t2", "--after", "t2"), "--after: a task is not placed after itself, `t2`"),
        ):
            with self.subTest(args=args):
                self.assert_refused("plan", "task", "move", *args, says=(says,))

    def test_set_changes_the_title_and_the_status(self) -> None:
        completed = self.pilot(
            "plan", "task", "set", "t2", "--title", "Import the 2019 recipes", "--status", "done"
        )

        self.assert_written(completed)
        self.assertTrue(completed.stdout.startswith("task t2: Import the 2019 recipes (done)\n"))
        expected = self.fixture_plan
        expected["tasks"][1].update(title="Import the 2019 recipes", status="done")
        self.assertEqual(self.plan_path.read_text(), canonical(expected))

    def test_set_is_refused_nothing_to_set_and_a_task_the_plan_has_not(self) -> None:
        self.assert_refused(
            "plan", "task", "set", "t2", says=("--title, --status: nothing to set",)
        )
        self.assert_refused(
            "plan",
            "task",
            "set",
            "t9",
            "--status",
            "done",
            says=("<task id>: the plan has no task `t9`",),
        )

    def test_add_and_set_take_a_title_of_25_words_and_refuse_one_over_as_the_engine_holds_it(
        self,
    ) -> None:
        """The engine holds a save of plan.json whose task's title is over 25
        words, counted as whitespace separates them: the title names the task
        alone, and what it waits on and the actions around it go into a note."""
        title = " ".join(["Bake"] * 25)
        self.assert_written(self.pilot("plan", "task", "add", "--id", "t4", "--title", title))
        self.assert_written(self.pilot("plan", "task", "set", "t2", "--title", f" {title}\n"))
        self.assertEqual([task["title"] for task in self.plan()["tasks"]][1::2], [title, title])
        says = (
            "--title: 26 words, over 25: a task's title names the task alone; what it waits on,"
            " what follows it and the actions related to it go into a note on the task"
            " (`pilot.py plan note add --task <task id>`)"
        )
        long = "Plan slice 067,\tafter t1 " + " ".join(["bake"] * 21)
        for args in (("add", "--id", "t5", "--title", long), ("set", "t1", "--title", long)):
            with self.subTest(args=args):
                self.assert_refused("plan", "task", *args, says=(says,))

    def test_remove_takes_the_task_out_of_the_plan(self) -> None:
        completed = self.pilot("plan", "task", "remove", "t3")

        self.assert_written(completed)
        expected = self.fixture_plan
        del expected["tasks"][2]
        self.assertEqual(self.plan_path.read_text(), canonical(expected))

    def test_remove_is_refused_while_the_task_has_open_notes_naming_them(self) -> None:
        plan = self.fixture_plan
        plan["tasks"][1]["notes"].append(
            {
                "id": "n7",
                "summary": "Sizes",
                "content": "Check the sizes.",
                "refs": [],
                "created": "2026-10-15T08:00:00Z",
            }
        )
        self.put_plan(plan)

        self.assert_refused(
            "plan", "task", "remove", "t2", says=("task `t2` has the open notes `n1`, `n7`",)
        )
        self.assert_refused(
            "plan", "task", "remove", "t9", says=("<task id>: the plan has no task `t9`",)
        )

    def test_list_prints_the_tasks_in_order(self) -> None:
        completed = self.pilot("plan", "task", "list")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            "t1 · done · Pick a storage format\n"
            "t2 · in_progress · Import the old recipes · notes n1\n"
            "t3 · pending · Publish the card view\n",
        )

    def test_a_writer_leaves_a_plan_canonical_in_the_record_s_order(self) -> None:
        shuffled = {
            "highest_task_number": 3,
            "highest_note_number": 2,
            "notes": self.fixture_plan["notes"],
            "tasks": [
                {"status": "done", "title": "Pick a storage format", "id": "t1"},
                *self.fixture_plan["tasks"][1:],
            ],
            "repo": "example/recipe-box",
        }
        self.plan_path.write_text(json.dumps(shuffled, indent=4))

        self.assert_written(self.pilot("plan", "task", "set", "t3", "--status", "in_progress"))

        expected = self.fixture_plan
        expected["ticket"] = None
        expected["tasks"][2]["status"] = "in_progress"
        self.assertEqual(self.plan_path.read_text(), canonical(expected))

    def test_a_plan_out_of_the_record_s_shape_is_refused(self) -> None:
        titled = json.loads(canonical(self.fixture_plan))
        titled["tasks"][0]["title"] = 7
        referred = json.loads(canonical(self.fixture_plan))
        referred["notes"][0]["refs"].append(5)
        for text, says in (
            ('{\n  "ticket": \n', "plan.json: "),
            (canonical({**self.fixture_plan, "owner": "dana"}), "the plan has the key `owner`"),
            (canonical({**self.fixture_plan, "tasks": {}}), "plan.json: `tasks` is not a list"),
            (canonical({**self.fixture_plan, "repo": 5}), "`repo` of the plan is not a string"),
            *(
                (
                    canonical({**self.fixture_plan, key: mark}),
                    f"plan.json: `{key}` of the plan is not a whole number",
                )
                for key in ("highest_note_number", "highest_task_number")
                for mark in ("7", None, True, 2.0, -5)
            ),
            (canonical(titled), "plan.json: `title` of a task is not a string"),
            (canonical(referred), "plan.json: `refs` of note `n2` holds 5, not a block id"),
        ):
            with self.subTest(text=text[:40]):
                self.plan_path.write_text(text)
                self.assert_refused(
                    "plan", "task", "add", "--id", "t4", "--title", "Bake", says=(says,)
                )
                self.assert_refused("plan", "note", "list", says=(says,))


class TestPlanNote(PilotCase):
    def test_add_puts_the_next_note_on_the_task_with_its_refs(self) -> None:
        started = datetime.now(UTC).replace(microsecond=0)

        completed = self.pilot(
            "plan",
            "note",
            "add",
            "--task",
            "t3",
            "--summary",
            "Photos first",
            "--ref",
            f"{OLD}/Q2",
            "--ref",
            f"{NOTES}/D1",
            "--ref",
            f"{OLD}/Q2",
            "Show the cards with a photo first.",
        )

        self.assert_written(completed)
        self.assertTrue(completed.stdout.startswith("note n3 added on task t3\n"))
        (note,) = self.plan()["tasks"][2]["notes"]
        created = datetime.strptime(note.pop("created"), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        self.assertLessEqual(started, created)
        self.assertLessEqual(created, datetime.now(UTC))
        self.assertEqual(
            note,
            {
                "id": "n3",
                "summary": "Photos first",
                "content": "Show the cards with a photo first.",
                "refs": [f"{OLD}/Q2", f"{NOTES}/D1"],
            },
        )

    def test_add_without_a_task_puts_the_note_on_the_plan_its_content_from_stdin(self) -> None:
        completed = self.pilot(
            "plan",
            "note",
            "add",
            "--summary",
            "Units",
            "-",
            stdin="Grams, never cups.\n\nAsk dana.\n",
        )

        self.assert_written(completed)
        self.assertTrue(completed.stdout.startswith("note n3 added on the plan\n"))
        notes = self.plan()["notes"]
        self.assertEqual([note["id"] for note in notes], ["n2", "n3"])
        self.assertEqual(notes[1]["content"], "Grams, never cups.\n\nAsk dana.")
        self.assertEqual(notes[1]["refs"], [])

    def test_add_is_refused_a_task_a_ref_and_a_text_the_record_would_not_take(self) -> None:
        for args, says in (
            (("--task", "t9", "--summary", "Units", "Grams."), "--task: the plan has no task `t9`"),
            (
                ("--summary", "Units", "--ref", f"{OLD}/Q9", "Grams."),
                f"--ref: `{OLD}/Q9` names no block",
            ),
            (
                ("--summary", "Units", "--ref", f"{IMPORTER}/W1", "Grams."),
                f"--ref: `{IMPORTER}/W1`",
            ),
            (("--summary", "Units", "--ref", "Q1", "Grams."), "--ref: `Q1`"),
            (("--summary", " ", "Grams."), "--summary: blank"),
            (("--summary", "Units", " "), "<text>|-: blank"),
        ):
            with self.subTest(args=args):
                self.assert_refused("plan", "note", "add", *args, says=(says,))

    def test_add_numbers_from_the_plan_s_mark_so_a_struck_note_s_id_is_never_issued_again(
        self,
    ) -> None:
        """n3 to n7 were struck: the next note is n8, the mark moves with it,
        and the note struck after it leaves the mark where it is."""
        self.put_plan({**self.fixture_plan, "highest_note_number": 7})

        completed = self.pilot("plan", "note", "add", "--summary", "Units", "Grams.")

        self.assert_written(completed)
        self.assertTrue(completed.stdout.startswith("note n8 added on the plan\n"))
        self.assertEqual([note["id"] for note in self.plan()["notes"]], ["n2", "n8"])
        self.assertEqual(self.plan()["highest_note_number"], 8)
        self.assertEqual(list(self.plan())[-2:], ["highest_note_number", "highest_task_number"])

        self.assert_written(self.pilot("plan", "note", "strike", "n8"))
        self.assertEqual(self.plan()["highest_note_number"], 8)
        completed = self.pilot("plan", "note", "add", "--task", "t3", "--summary", "Units", "Cups.")

        self.assert_written(completed)
        self.assertTrue(completed.stdout.startswith("note n9 added on task t3\n"))
        self.assertEqual(self.plan()["highest_note_number"], 9)

    def test_add_takes_an_open_note_s_number_over_the_mark_and_no_id_of_another_form(
        self,
    ) -> None:
        """An open note the mark has not counted yet, `n07` read as 7, and ids
        that carry no `n<k>`, which count for nothing."""
        for ids, mark, issued in (
            (["n07"], 2, "n8"),
            (["n12", "n3"], 4, "n13"),
            (["note-40", "n4a", "N9", "n²", "n"], 2, "n3"),
        ):
            with self.subTest(ids=ids):
                plan = json.loads(canonical(self.fixture_plan))
                plan["highest_note_number"] = mark
                plan["notes"] = [{**plan["notes"][0], "id": note_id} for note_id in ids]
                self.put_plan(plan)

                completed = self.pilot("plan", "note", "add", "--summary", "Units", "Grams.")

                self.assert_written(completed)
                self.assertTrue(completed.stdout.startswith(f"note {issued} added on the plan\n"))
                self.assertEqual(self.plan()["highest_note_number"], int(issued[1:]))

    def test_a_plan_without_the_mark_is_read_and_written_without_it(self) -> None:
        """A plan.json the server rendered before it kept the mark: its open
        notes number the next, and no write adds the key."""
        plan = json.loads(canonical(self.fixture_plan))
        del plan["highest_note_number"]
        self.put_plan(plan)

        completed = self.pilot("plan", "note", "add", "--summary", "Units", "Grams.")

        self.assert_written(completed)
        self.assertTrue(completed.stdout.startswith("note n3 added on the plan\n"))
        self.assertNotIn("highest_note_number", self.plan())
        self.assert_written(self.pilot("plan", "task", "set", "t3", "--status", "in_progress"))
        self.assertEqual(
            list(self.plan()), ["ticket", "repo", "tasks", "notes", "highest_task_number"]
        )
        listed = self.pilot("plan", "note", "list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("n3 · plan · Units\n", listed.stdout)

    def test_strike_takes_the_note_out_of_the_plan(self) -> None:
        for note_id, owner in (("n1", ("tasks", 1)), ("n2", ("notes",))):
            with self.subTest(note=note_id):
                self.put_plan(self.fixture_plan)
                completed = self.pilot("plan", "note", "strike", note_id)
                self.assert_written(completed)
                self.assertTrue(completed.stdout.startswith(f"note {note_id} struck\n"))
                expected = json.loads(canonical(self.fixture_plan))
                if owner == ("notes",):
                    expected["notes"] = []
                else:
                    expected["tasks"][1]["notes"] = []
                self.assertEqual(self.plan(), expected)

        self.assert_refused(
            "plan", "note", "strike", "n9", says=("<note id>: the plan has no open note `n9`",)
        )

    def test_list_shows_each_note_with_its_refs_blocks_as_they_stand(self) -> None:
        completed = self.pilot("plan", "note", "list")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            "n1 · t2 · Ask which years come over\n"
            "    Once the importer reads the old files, ask again.\n"
            f"    {OLD}/Q1 · Old recipes · answer: deferred → t2 by agent\n"
            "n2 · plan · Card layout after the import\n"
            "    The layout waits for real recipes; Markdown keeps it simple.\n"
            f"    {STORAGE}/D1 · Storage format · answer: Markdown by dana\n",
        )

    def test_list_makes_a_stale_note_plain(self) -> None:
        document = self.folder / "items" / "3-old-recipes.md"
        document.write_text(
            document.read_text()
            .replace("answer: deferred\nby: agent\n", "answer: Since 2015\nby: dana\nvia: chat\n")
            .replace("to: t2\n", "")
        )
        plan = self.fixture_plan
        plan["tasks"][1]["notes"][0]["refs"].append(f"{KEY}/A9")
        self.put_plan(plan)

        completed = self.pilot("plan", "note", "list", "--task", "t2")

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(
            completed.stdout,
            "n1 · t2 · Ask which years come over\n"
            "    Once the importer reads the old files, ask again.\n"
            f"    {OLD}/Q1 · Old recipes · answer: Since 2015 by dana via chat\n"
            f"    {KEY}/A9 · no block of this project's items\n",
        )

    def test_list_of_a_task_with_no_notes_and_of_a_task_the_plan_has_not(self) -> None:
        completed = self.pilot("plan", "note", "list", "--task", "t1")

        self.assertEqual((completed.returncode, completed.stdout), (0, "no open notes\n"))
        self.assert_refused(
            "plan", "note", "list", "--task", "t9", says=("--task: the plan has no task `t9`",)
        )


class TestPlanSet(PilotCase):
    def test_set_sets_and_clears_the_ticket_and_the_repo(self) -> None:
        for args, ticket, repo in (
            (("--ticket", "RB-40", "--repo", "example/cookbook"), "RB-40", "example/cookbook"),
            (("--no-ticket",), None, "example/cookbook"),
            (("--no-repo", "--ticket", "RB-41"), "RB-41", None),
        ):
            with self.subTest(args=args):
                completed = self.pilot("plan", "set", *args)
                self.assert_written(completed)
                self.assertTrue(
                    completed.stdout.startswith(
                        f"plan: ticket {ticket or 'none'} · repo {repo or 'none'}\n"
                    )
                )
                self.assertEqual((self.plan()["ticket"], self.plan()["repo"]), (ticket, repo))
                self.assertEqual(self.plan()["tasks"], self.fixture_plan["tasks"])

    def test_set_is_refused_nothing_to_set_and_a_blank_value(self) -> None:
        self.assert_refused("plan", "set", says=("nothing to set",))
        self.assert_refused("plan", "set", "--ticket", " ", says=("--ticket: blank",))
        self.assert_refused("plan", "set", "--repo", "", says=("--repo: blank",))


OLD_PATH = "items/3-old-recipes.md"
KEY_PATH = "items/4-put-the-backup-key-in-the-vault.md"
NOTES_PATH = "inbox/6-import-notes.md"
STORAGE_PATH = "items/2-storage-format.md"
ACTION = "```action id=A1\ncheck: the key opens last night's backup\n```\n"
DRAFT = (
    "---\ntitle: Soup club\nslug: soup-club\n---\n\nA soup a week.\n\n"
    "```decision id=D1\noptions:\n  - Tuesdays\n  - Fridays\n```\n"
)


class BlockCase(PilotCase):
    """A block verb's run on a document of the fixture."""

    def setUp(self) -> None:
        super().setUp()
        self.started = datetime.now(UTC).replace(microsecond=0)

    def path(self, relative: str) -> Path:
        return self.folder / relative

    def as_draft(self) -> None:
        """The fixture's project as a draft, its state in `timeline.json`, which
        decides how the engine reads `project.md`."""
        timeline_path = self.path("timeline.json")
        timeline = json.loads(timeline_path.read_text())
        timeline["project"]["state"] = "draft"
        timeline_path.write_text(json.dumps(timeline, indent=2) + "\n")

    def text(self, relative: str) -> str:
        return self.path(relative).read_bytes().decode()

    def edit(self, relative: str, old: str, new: str) -> None:
        text = self.text(relative)
        self.assertIn(old, text)
        self.path(relative).write_bytes(text.replace(old, new, 1).encode())

    def block(self, relative: str, local_id: str) -> dsl.Block:
        return next(b for b in dsl.parse(self.text(relative)).blocks if b.local_id == local_id)

    def assert_stamped(self, moment: datetime | None) -> datetime:
        """The time a write gave a line: UTC, to the second, of this run."""
        self.assertIsNotNone(moment)
        self.assertEqual(moment.utcoffset().total_seconds(), 0)
        self.assertEqual(moment.microsecond, 0)
        self.assertLessEqual(self.started, moment)
        self.assertLessEqual(moment, datetime.now(UTC))
        return moment

    def pilot(self, *args: str, stdin: str = "", **environment: str | None):
        self.before = self.files()
        return super().pilot(*args, stdin=stdin, **environment)

    def assert_block_written(self, completed: subprocess.CompletedProcess, *relatives: str) -> None:
        """Exit 0, and the files the run changed those named, and no other."""
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stderr, "")
        after, before = self.files(), self.before
        changed = {path for path in after | before if after.get(path) != before.get(path)}
        self.assertEqual(changed, {f"recipe-box/{relative}" for relative in relatives})


class TestAnswer(BlockCase):
    def test_answer_writes_the_block_s_agent_answer_as_the_engine_would(self) -> None:
        before = self.text(OLD_PATH)

        completed = self.pilot(
            "answer",
            OLD_PATH,
            "Q2",
            "--value",
            " Only the ones with a photo ",
            "--note",
            "The rest wait for the import.",
        )

        self.assert_block_written(completed, OLD_PATH)
        self.assertTrue(
            completed.stdout.startswith(
                f"block Q2 of {OLD_PATH} answered: Only the ones with a photo\n"
            )
        )
        at = self.assert_stamped(self.block(OLD_PATH, "Q2").at)
        self.assertEqual(
            self.text(OLD_PATH),
            before.replace(
                "default: Only the ones with a photo\n```\n",
                "default: Only the ones with a photo\n"
                "answer: Only the ones with a photo\n"
                "by: agent\n"
                f"at: {at.strftime('%Y-%m-%dT%H:%M:%SZ')}\n"
                "note: The rest wait for the import.\n"
                "```\n",
            ),
        )
        self.assertEqual(
            self.text(OLD_PATH),
            dsl.write_answer(
                before,
                "Q2",
                answer="Only the ones with a photo",
                by=dsl.AGENT,
                at=at,
                via=dsl.AnswerChannel.APP,
                note="The rest wait for the import.",
            ),
        )
        self.assertEqual(self.plan(), self.fixture_plan)

    def test_answer_replaces_pilot_s_own_answer_its_to_and_note_with_it(self) -> None:
        before = self.text(OLD_PATH)

        completed = self.pilot("answer", OLD_PATH, "Q1", "--value", "All of them")

        self.assert_block_written(completed, OLD_PATH)
        block = self.block(OLD_PATH, "Q1")
        self.assertEqual(
            (block.answer, block.by, block.to, block.note), ("All of them", "agent", None, None)
        )
        self.assertEqual(
            self.text(OLD_PATH),
            dsl.write_answer(
                before,
                "Q1",
                answer="All of them",
                by=dsl.AGENT,
                at=self.assert_stamped(block.at),
                via=dsl.AnswerChannel.APP,
            ),
        )

    def test_answer_claims_an_action_its_done_left_to_the_work_that_does_it(self) -> None:
        before = self.text(KEY_PATH)

        completed = self.pilot(
            "answer",
            KEY_PATH,
            "A1",
            "--value",
            "Pilot does it",
            "--note",
            "The work item Store the backup key does it.",
        )

        self.assert_block_written(completed, KEY_PATH)
        block = self.block(KEY_PATH, "A1")
        self.assertEqual(
            (block.answer, block.by, block.done, block.note),
            ("Pilot does it", "agent", None, "The work item Store the backup key does it."),
        )
        self.assertEqual(
            self.text(KEY_PATH),
            dsl.write_answer(
                before,
                "A1",
                answer="Pilot does it",
                by=dsl.AGENT,
                at=self.assert_stamped(block.at),
                via=dsl.AnswerChannel.APP,
                note="The work item Store the backup key does it.",
            ),
        )

        completed = self.pilot("done", KEY_PATH, "A1", "--note", "Stored.")

        self.assert_block_written(completed, KEY_PATH)
        block = self.block(KEY_PATH, "A1")
        self.assertEqual((block.answer, block.by, block.note), (None, "agent", "Stored."))
        self.assert_stamped(block.done)

    def test_answer_takes_its_note_from_stdin_and_keeps_the_file_s_line_endings(self) -> None:
        crlf = self.text(NOTES_PATH).replace("\n", "\r\n")
        self.path(NOTES_PATH).write_bytes(crlf.encode())

        completed = self.pilot(
            "answer",
            NOTES_PATH,
            "D1",
            "--value",
            "Merge both",
            "--note",
            "-",
            stdin="Both folders.\nThe newer wins a clash.\n",
        )

        self.assert_block_written(completed, NOTES_PATH)
        written = self.path(NOTES_PATH).read_bytes()
        self.assertEqual(written.count(b"\n"), written.count(b"\r\n"))
        block = self.block(NOTES_PATH, "D1")
        self.assertEqual(block.note, "Both folders.\nThe newer wins a clash.")
        self.assertEqual(
            written.decode(),
            dsl.write_answer(
                crlf,
                "D1",
                answer="Merge both",
                by=dsl.AGENT,
                at=self.assert_stamped(block.at),
                via=dsl.AnswerChannel.APP,
                note="Both folders.\nThe newer wins a clash.",
            ),
        )
        self.assertIn(
            b"note: |-\r\n    Both folders.\r\n    The newer wins a clash.\r\n```\r\n", written
        )

    def test_answer_writes_in_the_draft(self) -> None:
        self.as_draft()
        self.path("project.md").write_text(DRAFT)

        completed = self.pilot("answer", "project.md", "D1", "--value", "Fridays")

        self.assert_block_written(completed, "project.md")
        self.assertEqual(self.block("project.md", "D1").answer, "Fridays")


class TestDone(BlockCase):
    def test_done_marks_an_action_with_no_answer_done_by_agent(self) -> None:
        before = self.text(KEY_PATH)

        completed = self.pilot(
            "done",
            KEY_PATH,
            "A1",
            "--note",
            "-",
            stdin="The key is in the vault.\nLast night's backup opened with it.\n",
        )

        self.assert_block_written(completed, KEY_PATH)
        block = self.block(KEY_PATH, "A1")
        done = self.assert_stamped(block.done)
        self.assertTrue(
            completed.stdout.startswith(
                f"action A1 of {KEY_PATH} done at {done.strftime('%Y-%m-%dT%H:%M:%SZ')}\n"
            )
        )
        self.assertEqual((block.by, block.answer), ("agent", None))
        self.assertEqual(
            self.text(KEY_PATH),
            dsl.write_done(
                before,
                "A1",
                by=dsl.AGENT,
                at=done,
                note="The key is in the vault.\nLast night's backup opened with it.",
            ),
        )

    def test_done_settles_an_action_pilot_claimed(self) -> None:
        self.edit(
            KEY_PATH,
            ACTION,
            ACTION.replace(
                "```\n",
                "answer: Pilot does it\nby: agent\nat: 2026-10-14T09:00:00Z\n"
                "note: The work item Store the backup key does it.\n```\n",
            ),
        )
        before = self.text(KEY_PATH)

        completed = self.pilot("done", KEY_PATH, "A1", "--note", "Stored.")

        self.assert_block_written(completed, KEY_PATH)
        block = self.block(KEY_PATH, "A1")
        self.assertEqual((block.answer, block.by, block.note), (None, "agent", "Stored."))
        self.assertEqual(
            self.text(KEY_PATH),
            dsl.write_done(
                before, "A1", by=dsl.AGENT, at=self.assert_stamped(block.done), note="Stored."
            ),
        )

    def test_done_settles_an_action_pilot_deferred_the_work_having_done_it(self) -> None:
        self.edit(
            KEY_PATH,
            ACTION,
            ACTION.replace(
                "```\n", "answer: deferred\nby: agent\nat: 2026-10-14T09:00:00Z\nto: t3\n```\n"
            ),
        )
        before = self.text(KEY_PATH)

        completed = self.pilot("done", KEY_PATH, "A1", "--note", "Stored.")

        self.assert_block_written(completed, KEY_PATH)
        block = self.block(KEY_PATH, "A1")
        self.assertEqual((block.answer, block.to, block.by, block.note), (None, None, "agent", "Stored."))
        self.assertEqual(
            self.text(KEY_PATH),
            dsl.write_done(
                before, "A1", by=dsl.AGENT, at=self.assert_stamped(block.done), note="Stored."
            ),
        )

    def test_done_is_refused_a_block_that_is_no_action_pilot_claimed_or_left_open(self) -> None:
        answered = "answer: {}\nby: {}\nat: 2026-10-14T09:00:00Z\n"
        for lines, says in (
            (
                answered.format("deferred", "dana") + "to: t3\n",
                "<block id>: block A1 is answered by dana",
            ),
            (
                answered.format("Later", "agent"),
                "<block id>: action A1 holds answer: Later by agent",
            ),
            (
                "done: 2026-10-14T09:00:00Z\nby: agent\n",
                "action A1 holds done: 2026-10-14T09:00:00Z by agent",
            ),
            (
                "done: 2026-10-14T09:00:00Z\nby: dana\n",
                (
                    "<block id>: block A1 is done by dana: a change of meaning is a new block or a"
                    " new item (F32.7)"
                ),
            ),
            (
                answered.format("Pilot does it", "dana"),
                "<block id>: block A1 is answered by dana",
            ),
            (
                "options:\n  - Stored\n  - Lost\n",
                (
                    "<block id>: action A1 has options: it is answered with one of them"
                    " (`pilot.py answer`)"
                ),
            ),
        ):
            with self.subTest(lines=lines):
                self.path(KEY_PATH).write_text(
                    (FIXTURE / "recipe-box" / KEY_PATH)
                    .read_text()
                    .replace("backup\n```\n", f"backup\n{lines}```\n")
                )
                self.assert_refused("done", KEY_PATH, "A1", says=(says,))
        self.assert_refused(
            "done", OLD_PATH, "Q2", says=("<block id>: block Q2 is a question, not an action",)
        )


class TestDefer(BlockCase):
    def test_defer_writes_the_plan_note_then_the_block_s_deferral(self) -> None:
        before = self.text(OLD_PATH)

        completed = self.pilot(
            "defer",
            OLD_PATH,
            "Q2",
            "--to",
            "t3",
            "--summary",
            "Which photos the cards show",
            "--content",
            "When the card view is built, ask which photos it shows.",
            "--note",
            "The card view decides it.",
        )

        self.assert_block_written(completed, "plan.json", OLD_PATH)
        self.assertEqual(
            completed.stdout,
            f"note n3 added on task t3, refs {OLD}/Q2\nblock Q2 of {OLD_PATH} deferred to t3\n",
        )
        block = self.block(OLD_PATH, "Q2")
        at = self.assert_stamped(block.at)
        self.assertEqual(
            self.text(OLD_PATH),
            dsl.write_answer(
                before,
                "Q2",
                answer=dsl.DEFERRED,
                by=dsl.AGENT,
                at=at,
                via=dsl.AnswerChannel.APP,
                note="The card view decides it.",
                to="t3",
            ),
        )
        self.assertEqual(self.plan_path.read_text(), canonical(self.plan()))
        expected = json.loads(json.dumps(self.fixture_plan))
        expected["tasks"][2]["notes"].append(
            {
                "id": "n3",
                "summary": "Which photos the cards show",
                "content": "When the card view is built, ask which photos it shows.",
                "refs": [f"{OLD}/Q2"],
                "created": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        expected["highest_note_number"] = 3
        self.assertEqual(self.plan(), expected)

    def test_defer_numbers_its_note_from_the_plan_s_mark(self) -> None:
        self.put_plan({**self.fixture_plan, "highest_note_number": 7})

        completed = self.pilot("defer", OLD_PATH, "Q2", "--to", "t3", "--summary", "Photos")

        self.assert_block_written(completed, "plan.json", OLD_PATH)
        self.assertTrue(completed.stdout.startswith(f"note n8 added on task t3, refs {OLD}/Q2\n"))
        self.assertEqual(self.plan()["highest_note_number"], 8)
        self.assertEqual(self.block(OLD_PATH, "Q2").to, "t3")

    def test_defer_to_the_plan_puts_the_note_on_the_plan_its_content_from_stdin(self) -> None:
        completed = self.pilot(
            "defer",
            NOTES_PATH,
            "D1",
            "--to",
            "plan",
            "--summary",
            "Which folder wins",
            "--content",
            "-",
            stdin="At the project's end, ask dana.\n",
        )

        self.assert_block_written(completed, "plan.json", NOTES_PATH)
        self.assertTrue(
            completed.stdout.startswith(f"note n3 added on the plan, refs {NOTES}/D1\n")
        )
        note = self.plan()["notes"][-1]
        self.assertEqual(
            (note["id"], note["summary"], note["content"], note["refs"]),
            ("n3", "Which folder wins", "At the project's end, ask dana.", [f"{NOTES}/D1"]),
        )
        block = self.block(NOTES_PATH, "D1")
        self.assertEqual(
            (block.answer, block.by, block.to, block.note), ("deferred", "agent", "plan", None)
        )
        self.assertEqual(self.plan()["tasks"], self.fixture_plan["tasks"])

    def test_defer_without_content_gives_the_note_its_summary(self) -> None:
        completed = self.pilot("defer", OLD_PATH, "Q2", "--to", "t2", "--summary", "Photos too")

        self.assert_block_written(completed, "plan.json", OLD_PATH)
        note = self.plan()["tasks"][1]["notes"][-1]
        self.assertEqual((note["summary"], note["content"]), ("Photos too", "Photos too"))

    def test_defer_takes_an_action_to_the_running_task_which_answers_the_block(self) -> None:
        """A close-out's promotion, deferred to the run's own task, t2, the one in progress."""
        self.assertEqual(self.fixture_plan["tasks"][1]["status"], "in_progress")
        self.edit(
            NOTES_PATH,
            "  - Keep the newer\n```\n",
            "  - Keep the newer\n```\n\n```action id=A1\ncheck: production runs the build\n```\n",
        )
        before = self.text(NOTES_PATH)

        completed = self.pilot(
            "defer",
            NOTES_PATH,
            "A1",
            "--to",
            "t2",
            "--summary",
            "Promote once the run's continuation has ended",
            "--note",
            "The promotion takes the continuation's fixes.",
        )

        self.assert_block_written(completed, "plan.json", NOTES_PATH)
        block = self.block(NOTES_PATH, "A1")
        self.assertEqual(
            self.text(NOTES_PATH),
            dsl.write_answer(
                before,
                "A1",
                answer=dsl.DEFERRED,
                by=dsl.AGENT,
                at=self.assert_stamped(block.at),
                via=dsl.AnswerChannel.APP,
                note="The promotion takes the continuation's fixes.",
                to="t2",
            ),
        )
        self.assertEqual((block.answered, block.claimed, block.done), (True, False, None))
        note = self.plan()["tasks"][1]["notes"][-1]
        self.assertEqual(
            (note["summary"], note["refs"]),
            ("Promote once the run's continuation has ended", [f"{NOTES}/A1"]),
        )

    def test_defer_writes_the_note_first_so_a_failure_between_leaves_no_deferral_alone(
        self,
    ) -> None:
        module = pilot_module()
        written: list[Path] = []
        write = module._write

        def failing_after_the_plan(path: Path, text: str) -> None:
            written.append(path)
            if path != self.plan_path:
                raise OSError(28, "No space left on device")
            write(path, text)

        before = self.text(OLD_PATH)
        with (
            mock.patch.dict(os.environ, self.environment()),
            mock.patch.object(module, "_write", failing_after_the_plan),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(OSError),
        ):
            module.main(["defer", OLD_PATH, "Q2", "--to", "t3", "--summary", "Photos"])

        self.assertEqual(written, [self.plan_path, self.path(OLD_PATH)])
        self.assertEqual(self.plan()["tasks"][2]["notes"][0]["refs"], [f"{OLD}/Q2"])
        self.assertEqual(self.text(OLD_PATH), before)

    def test_defer_holds_one_lock_over_both_writes(self) -> None:
        module = pilot_module()
        events: list[str] = []
        locked, write = module._locked, module._write

        def taken() -> bool:
            probe = os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY)
            try:
                fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
            finally:
                os.close(probe)
            return False

        @contextlib.contextmanager
        def recorded_lock(project: object) -> Iterator[None]:
            with locked(project):
                events.append("lock")
                yield
                events.append("unlock")

        def recorded_write(path: Path, text: str) -> None:
            state = "taken" if taken() else "free"
            events.append(f"write {path.relative_to(self.folder).as_posix()}, the flock {state}")
            write(path, text)

        with (
            mock.patch.dict(os.environ, self.environment()),
            mock.patch.object(module, "_locked", recorded_lock),
            mock.patch.object(module, "_write", recorded_write),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            code = module.main(["defer", OLD_PATH, "Q2", "--to", "t3", "--summary", "Photos"])

        self.assertEqual(code, 0)
        self.assertEqual(
            events,
            [
                "lock",
                "write plan.json, the flock taken",
                f"write {OLD_PATH}, the flock taken",
                "unlock",
            ],
        )

    def test_defer_is_refused_a_to_the_plan_has_not_a_frozen_block_and_project_md_s_block(
        self,
    ) -> None:
        self.path("project.md").write_text(DRAFT)
        for args, says in (
            (
                (OLD_PATH, "Q2", "--to", "t9", "--summary", "Later"),
                "--to: `t9` names neither `plan` nor a task in the plan",
            ),
            (
                (STORAGE_PATH, "D1", "--to", "t3", "--summary", "Later"),
                (
                    "<block id>: block D1 is answered by dana: a change of meaning is a new block"
                    " or a new item (F32.7)"
                ),
            ),
            (
                ("project.md", "D1", "--to", "plan", "--summary", "Later"),
                (
                    "<file>: project.md is the project document, whose blocks no plan note may"
                    " name (D001)"
                ),
            ),
            (
                (OLD_PATH, "Q9", "--to", "t3", "--summary", "Later"),
                "<block id>: Cannot write an answer into block Q9 because the text has no block Q9",
            ),
            ((OLD_PATH, "Q2", "--to", "t3", "--summary", " "), "--summary: blank"),
            (
                (OLD_PATH, "Q2", "--to", "t3", "--summary", "Later", "--content", ""),
                "--content: blank",
            ),
        ):
            with self.subTest(args=args):
                self.assert_refused("defer", *args, says=(says,))
        self.as_draft()
        self.assert_refused(
            "defer",
            "project.md",
            "D1",
            "--to",
            "plan",
            "--summary",
            "Later",
            says=("<file>: project.md is the draft, whose blocks no plan note may name (D001)",),
        )


class TestTheBlockLock(BlockCase):
    def test_a_block_verb_holds_the_lock_from_its_read_to_its_write(self) -> None:
        """What another writer writes while the verb waits for the lock is in what the
        verb writes."""
        other = "\nAnother writer's line.\n"
        for args, landed in (
            (
                ("answer", OLD_PATH, "Q2", "--value", "Yes"),
                lambda: self.block(OLD_PATH, "Q2").answer == "Yes",
            ),
            (("done", KEY_PATH, "A1"), lambda: self.block(KEY_PATH, "A1").done is not None),
            (
                ("defer", NOTES_PATH, "D1", "--to", "t3", "--summary", "Later"),
                lambda: (
                    self.block(NOTES_PATH, "D1").to == "t3"
                    and self.plan()["tasks"][2]["notes"][-1]["refs"] == [f"{NOTES}/D1"]
                ),
            ),
        ):
            relative = args[1]
            with self.subTest(verb=args[0]):
                held = os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    fcntl.flock(held, fcntl.LOCK_EX)
                    before = self.files()
                    writer = subprocess.Popen(
                        self.command(*args),
                        cwd=ROOT,
                        env=self.environment(),
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                    )
                    self.addCleanup(writer.kill)
                    time.sleep(1)

                    self.assertIsNone(writer.poll())
                    self.assertEqual(self.files(), before)

                    self.path(relative).write_bytes((self.text(relative) + other).encode())
                    plan = self.plan()
                    plan["tasks"].append(
                        {
                            "id": f"o{len(plan['tasks'])}",
                            "title": f"Other {args[0]}",
                            "status": "pending",
                            "notes": [],
                        }
                    )
                    self.put_plan(plan)
                finally:
                    os.close(held)
                _, stderr = writer.communicate(timeout=30)

                self.assertEqual(writer.returncode, 0, stderr)
                self.assertTrue(self.text(relative).endswith(other))
                self.assertEqual(self.plan()["tasks"][-1]["title"], f"Other {args[0]}")
                self.assertTrue(landed())


class TestTheBlockRefusals(BlockCase):
    def test_a_block_a_person_answered_is_refused(self) -> None:
        self.assert_refused(
            "answer",
            STORAGE_PATH,
            "D1",
            "--value",
            "SQLite",
            says=(
                (
                    "<block id>: block D1 is answered by dana: a change of meaning is a new block"
                    " or a new item (F32.7)"
                ),
            ),
        )

    def test_a_block_id_the_file_has_not_is_refused(self) -> None:
        for args, says in (
            (
                ("answer", OLD_PATH, "Q9", "--value", "Yes"),
                "<block id>: Cannot write an answer into block Q9 because the text has no block Q9",
            ),
            (
                ("done", KEY_PATH, "A9"),
                "<block id>: Cannot mark block A9 done because the text has no block A9",
            ),
        ):
            with self.subTest(args=args):
                self.assert_refused(*args, says=(says,))

    def test_a_file_outside_items_inbox_and_project_md_is_refused(self) -> None:
        (self.folder / "items" / "old").mkdir()
        (self.folder / "items" / "old" / "7-soup.md").write_text(DRAFT)
        (self.folder / "items" / "7-soup.md").write_text(DRAFT)
        for name, says in (
            ("handbook.md", "<file>: handbook.md is no document a block is written in"),
            ("plan.json", "<file>: plan.json is no document a block is written in"),
            ("items/old/7-soup.md", "<file>: items/old/7-soup.md is no document"),
            ("items", "<file>: items is no document"),
            ("../reference.json", "<file>: ../reference.json is not in the project's folder"),
            ("items/9-soup.md", "<file>: no file at"),
            (
                "items/7-soup.md",
                (
                    "<file>: no item of timeline.json has the path items/7-soup.md;"
                    " an item's file is born through `add_item`"
                ),
            ),
        ):
            for verb in (
                ("answer", "--value", "Yes"),
                ("done",),
                ("defer", "--to", "plan", "--summary", "Later"),
            ):
                with self.subTest(name=name, verb=verb[0]):
                    self.assert_refused(verb[0], name, "D1", *verb[1:], says=(says,))

    def test_a_blank_value_a_deferral_and_a_blank_note_are_refused(self) -> None:
        for args, says in (
            (("--value", " "), "--value: blank"),
            (("--value", "deferred"), "--value: `deferred` is `pilot.py defer`'s"),
            (("--value", "Yes", "--note", ""), "--note: blank"),
        ):
            with self.subTest(args=args):
                self.assert_refused("answer", OLD_PATH, "Q2", *args, says=(says,))
        self.assert_refused(
            "done", KEY_PATH, "A1", "--note", "-", stdin="\n", says=("--note: blank",)
        )

    def test_a_file_that_is_not_utf8_text_is_refused(self) -> None:
        for content in (b"\xff\xfe# Import notes\n", b"# Import\x00 notes\n"):
            with self.subTest(content=content):
                self.path(NOTES_PATH).write_bytes(content)
                self.assert_refused(
                    "answer",
                    NOTES_PATH,
                    "D1",
                    "--value",
                    "Yes",
                    says=(f"<file>: {NOTES_PATH} is not UTF-8 text, or holds a NUL",),
                )


class TestTheValidation(BlockCase):
    """`validate()` before the write, on what the tree carries (the Q1 ruling)."""

    def test_a_fault_of_the_text_refuses_the_write_naming_the_engine_s_rule(self) -> None:
        self.edit(
            OLD_PATH,
            "default: Only the ones with a photo\n```\n",
            "default: Only the ones with a photo\n```\n\n```question id=Q3\nrecommend: Yes\n```\n",
        )
        self.assert_refused(
            "answer",
            OLD_PATH,
            "Q2",
            "--value",
            "Yes",
            says=(
                (
                    "<file>: the engine would hold the write:\n"
                    f"recipe-box/{OLD_PATH}:28: block Q3: a question takes no `recommend`"
                ),
            ),
        )

    def test_a_fault_refuses_defer_before_either_write(self) -> None:
        self.edit(
            OLD_PATH,
            "default: Only the ones with a photo\n```\n",
            "default: Only the ones with a photo\n```\n\n```question id=Q3\nrecommend: Yes\n```\n",
        )
        self.assert_refused(
            "defer",
            OLD_PATH,
            "Q2",
            "--to",
            "t3",
            "--summary",
            "Later",
            says=(
                (
                    "<file>: the engine would hold the write:\n"
                    f"recipe-box/{OLD_PATH}:29: block Q3: a question takes no `recommend`"
                ),
            ),
        )

    def test_a_because_reference_json_has_not_refuses_the_write(self) -> None:
        confirmation = (
            "\n```decision id=D2\ntype: confirmation\nproposal: Delete the old folder\n"
            "because: {}\n```\n"
        )
        for because, code in (("hunch", 2), ("irreversible", 0), ("standing-grant", 0)):
            with self.subTest(because=because):
                self.path(NOTES_PATH).write_text(
                    (FIXTURE / "recipe-box" / NOTES_PATH).read_text() + confirmation.format(because)
                )
                if code == 2:
                    self.assert_refused(
                        "answer",
                        NOTES_PATH,
                        "D2",
                        "--value",
                        "Yes",
                        says=(
                            (
                                f"recipe-box/{NOTES_PATH}:14: block D2: `because: hunch` is not a"
                                " confirmation reason (auto-pilot-off, irreversible, product-hold,"
                                " rider, self-approval, standing-grant); the reasons are in"
                                " `reference.json`"
                            ),
                        ),
                    )
                else:
                    completed = self.pilot("answer", NOTES_PATH, "D2", "--value", "Yes")
                    self.assert_block_written(completed, NOTES_PATH)

    def test_the_document_s_own_rules_hold_the_title_of_an_item_and_the_draft_s_slug(
        self,
    ) -> None:
        self.edit(KEY_PATH, "title: Put the backup key in the vault\n", "")
        self.assert_refused(
            "done",
            KEY_PATH,
            "A1",
            says=(
                (
                    f"recipe-box/{KEY_PATH}: the item has no title: give it `title` in the front"
                    " matter or a first heading"
                ),
            ),
        )
        self.as_draft()
        self.path("project.md").write_text(DRAFT.replace("slug: soup-club", "slug: Soup_Club"))
        self.assert_refused(
            "answer",
            "project.md",
            "D1",
            "--value",
            "Fridays",
            says=(
                (
                    "recipe-box/project.md:3: front matter: `slug: Soup_Club` is not lower-case"
                    " letters, digits and hyphens"
                ),
            ),
        )

    def test_project_md_past_create_takes_the_handbook_s_rules_and_reads_no_slug(self) -> None:
        """Past Create project the engine ingests `project.md` as the handbook's
        kind (PilotApp's engine/ingest.py): its slug moves nothing, and no
        slug, however written, holds the write."""
        self.path("project.md").write_text(DRAFT.replace("slug: soup-club", "slug: Soup_Club"))

        completed = self.pilot("answer", "project.md", "D1", "--value", "Fridays")

        self.assert_block_written(completed, "project.md")
        self.assertEqual(self.block("project.md", "D1").answer, "Fridays")

    def test_project_md_is_read_as_the_draft_while_its_project_is_one(self) -> None:
        module = pilot_module()
        project = module.Project(self.folder)
        self.path("project.md").write_text(DRAFT)
        self.assertIs(module._document(project, "project.md").kind, dsl.DocumentKind.HANDBOOK)
        self.as_draft()
        self.assertIs(module._document(project, "project.md").kind, dsl.DocumentKind.DRAFT)
        self.assertIs(module._document(project, OLD_PATH).kind, dsl.DocumentKind.OWN_ITEM)

    def test_what_the_tree_does_not_carry_is_left_to_the_check(self) -> None:
        self.edit(OLD_PATH, "step: t2\n", "step: t0\nfor: erin\n")
        self.edit(
            OLD_PATH,
            "default: Only the ones with a photo\n```\n",
            "default: Only the ones with a photo\n```\n\n"
            "```question id=Q3\nanswer: Grams\nby: erin\nat: 2026-10-14T09:00:00Z\n```\n",
        )
        plan = json.loads(json.dumps(self.fixture_plan))
        del plan["tasks"][1]
        self.put_plan(plan)

        completed = self.pilot("answer", OLD_PATH, "Q2", "--value", "Yes")

        self.assert_block_written(completed, OLD_PATH)
        self.assertEqual(self.block(OLD_PATH, "Q1").to, "t2")
        self.assertEqual(self.block(OLD_PATH, "Q2").by, "agent")


if __name__ == "__main__":
    unittest.main()
