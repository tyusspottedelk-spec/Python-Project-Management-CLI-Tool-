import json
import os
import tempfile

from models import Project, Task, User


class StorageError(Exception):
    """Raised when persisted project data cannot be read or written."""


class StorageService:
    """Load and save the related model collections in a JSON file."""

    def __init__(self, path):
        """Configure the JSON file location."""
        self.path = path

    def load(self):
        """Read model collections, or return empty collections when missing."""
        try:
            with open(self.path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return [], [], []
        except json.JSONDecodeError as error:
            raise StorageError(f"Data file {self.path!r} contains invalid JSON: {error}") from error
        except OSError as error:
            raise StorageError(f"Could not read {self.path!r}: {error}") from error

        try:
            users = [User.from_dict(item) for item in data["users"]]
            projects = [Project.from_dict(item) for item in data["projects"]]
            tasks = [Task.from_dict(item) for item in data["tasks"]]
        except (KeyError, TypeError, ValueError) as error:
            raise StorageError(f"Data file {self.path!r} has an invalid structure.") from error
        self._validate(users, projects, tasks)
        return users, projects, tasks

    def save(self, users, projects, tasks):
        """Validate and atomically persist all user, project, and task records."""
        self._validate(users, projects, tasks)
        data = {
            "users": [user.to_dict() for user in users],
            "projects": [project.to_dict() for project in projects],
            "tasks": [task.to_dict() for task in tasks],
        }
        parent = os.path.dirname(os.path.abspath(self.path))
        try:
            os.makedirs(parent, exist_ok=True)
            descriptor, temporary_path = tempfile.mkstemp(
                prefix=".project-manager-", dir=parent, text=True
            )
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as file:
                    json.dump(data, file, indent=2, ensure_ascii=False)
                    file.write("\n")
                os.replace(temporary_path, self.path)
            except Exception:
                try:
                    os.unlink(temporary_path)
                except FileNotFoundError:
                    pass
                raise
        except OSError as error:
            raise StorageError(f"Could not save {self.path!r}: {error}") from error

    @staticmethod
    def _validate(users, projects, tasks):
        """Reject duplicate IDs and invalid or inconsistent relationships."""
        if any(not isinstance(user.id, str) or not user.id for user in users):
            raise StorageError("Data contains a user with an invalid ID.")
        if any(not isinstance(project.id, str) or not project.id for project in projects):
            raise StorageError("Data contains a project with an invalid ID.")
        if any(not isinstance(task.id, str) or not task.id for task in tasks):
            raise StorageError("Data contains a task with an invalid ID.")
        if any(
            not isinstance(user.project_ids, list)
            or any(not isinstance(project_id, str) for project_id in user.project_ids)
            for user in users
        ):
            raise StorageError("Data contains an invalid user/project relationship.")
        if any(
            not isinstance(project.user_id, str)
            or not isinstance(project.task_ids, list)
            or any(not isinstance(task_id, str) for task_id in project.task_ids)
            for project in projects
        ):
            raise StorageError("Data contains an invalid project/task relationship.")
        if any(
            not isinstance(task.project_id, str)
            or (task.assigned_to is not None and not isinstance(task.assigned_to, str))
            for task in tasks
        ):
            raise StorageError("Data contains a task with an invalid relationship.")
        user_ids = {user.id for user in users}
        project_ids = {project.id for project in projects}
        task_ids = {task.id for task in tasks}
        if len(user_ids) != len(users) or len(project_ids) != len(projects) or len(task_ids) != len(tasks):
            raise StorageError("Data contains duplicate record IDs.")

        users_by_id = {user.id: user for user in users}
        projects_by_id = {project.id: project for project in projects}
        tasks_by_id = {task.id: task for task in tasks}
        for project in projects:
            if project.user_id not in user_ids:
                raise StorageError("Data contains a project with an unknown owner.")
            if project.id not in users_by_id[project.user_id].project_ids:
                raise StorageError("Data contains an inconsistent user/project relationship.")
            if any(task_id not in task_ids for task_id in project.task_ids):
                raise StorageError("Data contains a project with an unknown task.")
        for user in users:
            if any(project_id not in project_ids for project_id in user.project_ids):
                raise StorageError("Data contains a user with an unknown project.")
        for task in tasks:
            project = projects_by_id.get(task.project_id)
            if not project or task.id not in project.task_ids:
                raise StorageError("Data contains an inconsistent project/task relationship.")
            if task.assigned_to is not None and task.assigned_to not in user_ids:
                raise StorageError("Data contains a task with an unknown assignee.")
