import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock, patch

import requests

from main import main
from models import Person, Project, Task, User
from services.ai_client import AIClient, AIClientError
from services.project_service import ProjectManagementError, ProjectManagementService
from services.storage_service import StorageError, StorageService


class ProjectManagementTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.directory.name, "data", "project_data.json")
        self.storage = StorageService(self.path)
        self.manager = ProjectManagementService(self.storage)

    def tearDown(self):
        self.directory.cleanup()

    def test_creates_name_only_user_and_persists_relationships(self):
        user = self.manager.add_user("Alex")
        project = self.manager.add_project(
            user.name, "CLI Tool", "Track work", "2026-12-31"
        )
        task = self.manager.add_task(project.title, "Implement command", assigned_to=user.id)
        self.manager.edit_task(project.title, task.title, status="in_progress")

        users, projects, tasks = self.storage.load()
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0].project_ids, [project.id])
        self.assertEqual(projects[0].task_ids, [task.id])
        self.assertEqual(projects[0].due_date, "2026-12-31")
        self.assertEqual(tasks[0].assigned_to, user.id)
        self.assertEqual(tasks[0].status, "in_progress")

    def test_updates_project_and_marks_task_done(self):
        self.manager.add_user("Alex", "alex@example.com")
        project = self.manager.add_project("Alex", "CLI Tool")
        self.manager.add_task(project.title, "Implement command")
        self.manager.edit_project(
            project.title, title="Team CLI", description="Updated", due_date="2027-01-15"
        )
        task = self.manager.complete_task("Team CLI", "Implement command")

        self.assertEqual(task.status, "done")
        stored_project = self.manager.project("Team CLI")
        self.assertEqual(stored_project.description, "Updated")
        self.assertEqual(stored_project.due_date, "2027-01-15")

    def test_rejects_invalid_date_and_duplicate_task_title(self):
        self.manager.add_user("Alex")
        self.manager.add_project("Alex", "CLI Tool")
        with self.assertRaisesRegex(ProjectManagementError, "YYYY-MM-DD"):
            self.manager.add_project("Alex", "Invalid Date", due_date="tomorrow")
        self.manager.add_task("CLI Tool", "Implement command")
        with self.assertRaisesRegex(ProjectManagementError, "already exists"):
            self.manager.add_task("CLI Tool", "implement COMMAND")

    def test_detects_ambiguous_user_names(self):
        self.manager.add_user("Alex", "alex1@example.com")
        self.manager.add_user("Alex", "alex2@example.com")
        with self.assertRaisesRegex(ProjectManagementError, "use an ID"):
            self.manager.add_project("Alex", "CLI Tool")

    def test_models_use_inheritance_and_validated_properties(self):
        user = self.manager.add_user("Alex")
        self.assertIsInstance(user, Person)
        with self.assertRaisesRegex(ValueError, "Name cannot be empty"):
            user.name = " "
        with self.assertRaisesRegex(ValueError, "Task status"):
            Task("Implement command", "project-id").status = "blocked"

    def test_malformed_json_is_reported(self):
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("{")
        with self.assertRaisesRegex(StorageError, "invalid JSON"):
            self.storage.load()


class CliTests(unittest.TestCase):
    def test_cli_commands_share_persisted_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "data.json")
            output = StringIO()
            commands = [
                ["add-user", "--name", "Alex"],
                ["add-project", "--user", "Alex", "--title", "CLI Tool"],
                ["add-task", "--project", "CLI Tool", "--title", "Implement command"],
                [
                    "complete-task",
                    "--project",
                    "CLI Tool",
                    "--task",
                    "Implement command",
                ],
                ["list-tasks", "--project", "CLI Tool"],
            ]
            with redirect_stdout(output):
                for command in commands:
                    self.assertEqual(main(["--data", path, *command]), 0)
                with patch(
                    "main.AIClient.summarize_project",
                    return_value="Progress is on track.",
                ):
                    self.assertEqual(
                        main(
                            [
                                "--data",
                                path,
                                "summarize-project",
                                "--project",
                                "CLI Tool",
                            ]
                        ),
                        0,
                    )
            self.assertIn("Implement command", output.getvalue())
            self.assertIn("done", output.getvalue())
            self.assertIn("Progress is on track.", output.getvalue())


class AIClientTests(unittest.TestCase):
    def test_sends_project_details_to_external_service(self):
        client = AIClient(api_key="test-key", base_url="https://example.test/v1")
        response = Mock()
        response.json.return_value = {"choices": [{"message": {"content": "On track."}}]}
        with patch("services.ai_client.requests.post", return_value=response) as post:
            summary = client.summarize_project(
                Project("CLI Tool", "Track work", "2026-12-31"),
                [Task("Implement command", "project-id", status="in_progress")],
            )

        self.assertEqual(summary, "On track.")
        self.assertEqual(post.call_args.args[0], "https://example.test/v1/chat/completions")
        self.assertIn("Implement command: in_progress", post.call_args.kwargs["json"]["messages"][1]["content"])

    def test_requires_api_key(self):
        client = AIClient(api_key="")
        with patch.dict(os.environ, {"PROJECT_MANAGER_API_KEY": ""}):
            with self.assertRaisesRegex(AIClientError, "PROJECT_MANAGER_API_KEY"):
                client.summarize_project(Project("CLI Tool"), [])

    def test_reports_service_connection_failure(self):
        client = AIClient(api_key="test-key")
        with patch(
            "services.ai_client.requests.post",
            side_effect=requests.ConnectionError("offline"),
        ):
            with self.assertRaisesRegex(AIClientError, "request failed"):
                client.summarize_project(Project("CLI Tool"), [])


if __name__ == "__main__":
    unittest.main()
