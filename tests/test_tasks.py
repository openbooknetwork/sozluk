"""A book takes the tasks up with a few lines of its own: the starter of book/ loads in Winslow as it is."""

import shutil
import sys
from pathlib import Path

from winslow.orchestrator import Orchestrator

from sozluk import AGENTS, tasks

BOOK = Path(__file__).parents[1] / "book"


def workflow(tmp_path, monkeypatch, story="a-story", kinds=("terms",)):
    shutil.copytree(BOOK / "workflows", tmp_path / "workflows")
    (tmp_path / "content" / story / "pages" / "010-sea" / "010-mylae" / "text").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["winslow", "show", "--workflow", "glossary", "--initialize", "--story", story,
                                      "--kinds", *kinds])
    base, unknown = Orchestrator.parse_args()
    orchestrator = Orchestrator(base, unknown_args=unknown)
    orchestrator.workflow_registry.collect_classes(orchestrator.directory)
    orchestrator._collect_caches()
    kind = orchestrator.workflow_registry["glossary"]
    made = kind(orchestrator.orchestrator_config, orchestrator._parse_workflow_args(kind), root_dir=orchestrator.directory)
    made.initialize_tasks()
    return made


def test_the_starter_workflow_loads_its_tasks_of_the_terms_and_of_the_people(tmp_path, monkeypatch):
    agents = {task.get_name(): task.get_agent_name() for task in workflow(tmp_path, monkeypatch).tasks}
    assert agents == {"pick-terms": "glossary-picker", "write-entries": "glossary-writer",
                      "find-entry-images": "glossary-image-finder", "place-entry-images": "glossary-image-finder",
                      "review-entries": "glossary-reviewer",
                      "pick-people": "people-picker", "review-people-list": "people-reviewer",
                      "name-people": "people-namer", "review-people-names": "people-name-reviewer",
                      "write-people": "people-writer", "find-person-images": "people-image-finder",
                      "review-people": "people-reviewer", "place-person-images": "people-image-finder",
                      "retire-people-translations": "people-writer"}
    # every agent a task names has its role file in the starter, and the namer alone asks for the larger model
    roles = Path(__file__).parents[1] / "book" / ".claude" / "agents"
    assert all((roles / f"{agent}.md").is_file() for agent in agents.values())
    assert "model: opus" in (roles / "people-namer.md").read_text()


def test_a_signal_names_the_shared_instructions_and_the_books_own_where_it_has_them(tmp_path, monkeypatch):
    made = workflow(tmp_path, monkeypatch)
    pick = next(task for task in made.tasks if task.get_name() == "pick-terms")
    context = pick.agent_context()
    assert context["instructions"] == str((AGENTS / "pick_terms.md").resolve())
    assert context["list"] == "content/a-story/.plan/glossary/terms.yaml" and context["most_on_a_page"] == 3
    assert "book_rules" not in context and "book_instructions" not in context
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "glossary.md").write_text("# This book's rules\n")
    (tmp_path / "workflows" / "glossary" / "tasks" / "glossary" / "pick_terms.md").write_text("# Here\n")
    context = pick.agent_context()
    assert context["book_rules"] == tasks.BOOK_RULES
    assert context["book_instructions"] == "workflows/glossary/tasks/glossary/pick_terms.md"


def test_every_task_has_its_shared_instructions():
    for name in ("glossary.md", "glossary-translation.md", "pick_terms.md", "write_entries.md",
                 "find_entry_images.md", "review_entries.md"):
        assert (AGENTS / name).is_file()
