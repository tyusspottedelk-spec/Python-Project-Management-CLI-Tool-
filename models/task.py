from uuid import uuid4


class Task:
    """A task belonging to one project and optionally assigned to a user."""

    instances_created = 0
    VALID_STATUSES = ("todo", "in_progress", "done")

    def __init__(
        self,
        title,
        project_id,
        description="",
        status="todo",
        assigned_to=None,
        id=None,
    ):
        """Initialize task details, status, project, and optional assignee."""
        self.title = title
        self.project_id = project_id
        self.description = description
        self.status = status
        self.assigned_to = assigned_to
        self.id = id or str(uuid4())
        Task.instances_created += 1

    @property
    def title(self):
        """Return the task title."""
        return self._title

    @title.setter
    def title(self, value):
        """Set a non-empty task title."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Task title cannot be empty.")
        self._title = value.strip()

    @property
    def description(self):
        """Return the task description."""
        return self._description

    @description.setter
    def description(self, value):
        """Set the task description."""
        if not isinstance(value, str):
            raise ValueError("Task description must be text.")
        self._description = value.strip()

    @property
    def status(self):
        """Return the current task status."""
        return self._status

    @status.setter
    def status(self, value):
        """Set a supported task status."""
        if value not in self.VALID_STATUSES:
            raise ValueError(
                "Task status must be one of: todo, in_progress, done."
            )
        self._status = value

    @property
    def assigned_to(self):
        """Return the assigned user's ID, or None when unassigned."""
        return self._assigned_to

    @assigned_to.setter
    def assigned_to(self, value):
        """Set the assigned user's ID or clear the assignment."""
        if value is not None and not isinstance(value, str):
            raise ValueError("Task assignee must be a user ID or None.")
        self._assigned_to = value

    @classmethod
    def for_project(cls, tasks, project_id):
        """Select all tasks belonging to the given project ID."""
        return [task for task in tasks if task.project_id == project_id]

    def to_dict(self):
        """Serialize task fields and relationships."""
        return {
            "id": self.id,
            "title": self.title,
            "project_id": self.project_id,
            "description": self.description,
            "status": self.status,
            "assigned_to": self.assigned_to,
        }

    @classmethod
    def from_dict(cls, data):
        """Create a task from a serialized mapping."""
        return cls(**data)

    def __str__(self):
        """Format the task for human-readable CLI output."""
        return f"{self.title} [{self.id}] - {self.status}"

    def __repr__(self):
        """Return a developer-oriented representation of the task."""
        return f"Task(title={self.title!r}, id={self.id!r}, status={self.status!r})"
