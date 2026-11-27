from datetime import date

from models import Project, Task, User

from .storage_service import StorageError


class ProjectManagementError(Exception):
    """An expected project operation error suitable for CLI display."""


class ProjectManagementService:
    """Apply project-management operations and persist each mutation."""

    def __init__(self, storage):
        """Load the current model collections from a storage service."""
        self.storage = storage
        try:
            self.users, self.projects, self.tasks = storage.load()
        except StorageError as error:
            raise ProjectManagementError(str(error)) from error

    def _save(self):
        """Persist the current model collections with user-facing errors."""
        try:
            self.storage.save(self.users, self.projects, self.tasks)
        except StorageError as error:
            raise ProjectManagementError(str(error)) from error

    @staticmethod
    def _one(matches, kind, reference):
        """Return one match or report missing and ambiguous references."""
        if not matches:
            raise ProjectManagementError(f"No {kind} matches {reference!r}.")
        if len(matches) > 1:
            ids = ", ".join(item.id for item in matches)
            raise ProjectManagementError(
                f"More than one {kind} matches {reference!r}; use an ID ({ids})."
            )
        return matches[0]

    def user(self, reference):
        """Resolve a user by ID, name, or email."""
        return self._one(User.find(self.users, reference), "user", reference)

    def project(self, reference):
        """Resolve a project by ID or title."""
        return self._one(
            [project for project in self.projects if reference in (project.id, project.title)],
            "project",
            reference,
        )

    def task(self, project, reference):
        """Resolve a task by ID or title within a project."""
        return self._one(
            [
                task
                for task in self.tasks
                if task.project_id == project.id and reference in (task.id, task.title)
            ],
            "task",
            reference,
        )

    @staticmethod
    def _required(value, label):
        """Strip and validate required text input."""
        if not value or not value.strip():
            raise ProjectManagementError(f"{label} cannot be empty.")
        return value.strip()

    @staticmethod
    def _date(value):
        """Normalize an optional ISO date or raise a CLI-friendly error."""
        if not value:
            return None
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError as error:
            raise ProjectManagementError("Due date must use YYYY-MM-DD format.") from error

    def add_user(self, name, email=""):
        """Create and persist a user with an optional unique email."""
        name = self._required(name, "Name")
        email = email.strip()
        if email and any(user.email.casefold() == email.casefold() for user in self.users):
            raise ProjectManagementError(f"A user with email {email!r} already exists.")
        user = User(name=name, email=email)
        self.users.append(user)
        self._save()
        return user

    def list_users(self):
        """Return all users currently loaded by the service."""
        return self.users

    def add_project(self, user_reference, title, description="", due_date=None):
        """Create a project owned by the referenced user."""
        user = self.user(user_reference)
        title = self._required(title, "Project title")
        if any(project.title.casefold() == title.casefold() for project in self.projects):
            raise ProjectManagementError(f"A project titled {title!r} already exists.")
        project = Project(
            title=title,
            description=description.strip(),
            due_date=self._date(due_date),
            user_id=user.id,
        )
        self.projects.append(project)
        user.add_project(project.id)
        self._save()
        return project

    def list_projects(self, user_reference):
        """Return all projects owned by the referenced user."""
        user = self.user(user_reference)
        return Project.for_user(self.projects, user.id)

    def edit_project(self, reference, title=None, description=None, due_date=None):
        """Update supplied project fields and persist the change."""
        project = self.project(reference)
        if title is None and description is None and due_date is None:
            raise ProjectManagementError("Provide at least one project field to update.")
        if title is not None:
            title = self._required(title, "Project title")
            if any(
                other.id != project.id and other.title.casefold() == title.casefold()
                for other in self.projects
            ):
                raise ProjectManagementError(f"A project titled {title!r} already exists.")
            project.title = title
        if description is not None:
            project.description = description.strip()
        if due_date is not None:
            project.due_date = self._date(due_date)
        self._save()
        return project

    def add_task(self, project_reference, title, description="", assigned_to=None):
        """Create a task in a project with an optional user assignment."""
        project = self.project(project_reference)
        title = self._required(title, "Task title")
        if any(
            task.project_id == project.id and task.title.casefold() == title.casefold()
            for task in self.tasks
        ):
            raise ProjectManagementError(f"A task titled {title!r} already exists in this project.")
        assignee = self.user(assigned_to) if assigned_to else None
        task = Task(
            title=title,
            project_id=project.id,
            description=description.strip(),
            assigned_to=assignee.id if assignee else None,
        )
        self.tasks.append(task)
        project.add_task(task.id)
        self._save()
        return task

    def list_tasks(self, project_reference):
        """Return all tasks belonging to the referenced project."""
        project = self.project(project_reference)
        return Task.for_project(self.tasks, project.id)

    def edit_task(
        self, project_reference, task_reference, title=None, status=None, assigned_to=None
    ):
        """Update a task's title, status, and/or assignee."""
        project = self.project(project_reference)
        task = self.task(project, task_reference)
        if title is None and status is None and assigned_to is None:
            raise ProjectManagementError("Provide at least one task field to update.")
        if title is not None:
            title = self._required(title, "Task title")
            if any(
                other.id != task.id
                and other.project_id == project.id
                and other.title.casefold() == title.casefold()
                for other in self.tasks
            ):
                raise ProjectManagementError(
                    f"A task titled {title!r} already exists in this project."
                )
            task.title = title
        if status is not None:
            if status not in ("todo", "in_progress", "done"):
                raise ProjectManagementError(
                    "Task status must be one of: todo, in_progress, done."
                )
            task.status = status
        if assigned_to is not None:
            task.assigned_to = None if assigned_to.casefold() == "none" else self.user(assigned_to).id
        self._save()
        return task

    def complete_task(self, project_reference, task_reference):
        """Mark a project task as done and persist the update."""
        project = self.project(project_reference)
        task = self.task(project, task_reference)
        task.status = "done"
        self._save()
        return task
