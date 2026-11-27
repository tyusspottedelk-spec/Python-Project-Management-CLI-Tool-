from datetime import date
from uuid import uuid4


class Project:
    """A project owned by one user and containing task IDs."""

    instances_created = 0

    def __init__(
        self,
        title,
        description="",
        due_date=None,
        user_id="",
        id=None,
        task_ids=None,
    ):
        """Initialize project details and its one-to-many task relationship."""
        self.title = title
        self.description = description
        self.due_date = due_date
        self.user_id = user_id
        self.id = id or str(uuid4())
        self.task_ids = list(task_ids or [])
        Project.instances_created += 1

    @property
    def title(self):
        """Return the project title."""
        return self._title

    @title.setter
    def title(self, value):
        """Set a non-empty project title."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Project title cannot be empty.")
        self._title = value.strip()

    @property
    def description(self):
        """Return the project description."""
        return self._description

    @description.setter
    def description(self, value):
        """Set the project description."""
        if not isinstance(value, str):
            raise ValueError("Project description must be text.")
        self._description = value.strip()

    @property
    def due_date(self):
        """Return the ISO-formatted due date, if one is set."""
        return self._due_date

    @due_date.setter
    def due_date(self, value):
        """Set a valid ISO-formatted due date or clear it."""
        if value in (None, ""):
            self._due_date = None
            return
        if not isinstance(value, str):
            raise ValueError("Due date must use YYYY-MM-DD format.")
        try:
            self._due_date = date.fromisoformat(value).isoformat()
        except ValueError as error:
            raise ValueError("Due date must use YYYY-MM-DD format.") from error

    def add_task(self, task_id):
        """Associate a task ID with this project once."""
        if task_id not in self.task_ids:
            self.task_ids.append(task_id)

    @classmethod
    def for_user(cls, projects, user_id):
        """Select all projects owned by the given user ID."""
        return [project for project in projects if project.user_id == user_id]

    def to_dict(self):
        """Serialize project fields and task relationships."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "due_date": self.due_date,
            "user_id": self.user_id,
            "task_ids": list(self.task_ids),
        }

    @classmethod
    def from_dict(cls, data):
        """Create a project from a serialized mapping."""
        return cls(**data)

    def __str__(self):
        """Format the project for human-readable CLI output."""
        due = self.due_date or "no due date"
        return f"{self.title} [{self.id}] - due {due}; {self.description or 'no description'}"

    def __repr__(self):
        """Return a developer-oriented representation of the project."""
        return f"Project(title={self.title!r}, id={self.id!r}, user_id={self.user_id!r})"
