from uuid import uuid4

from .person import Person


class User(Person):
    """A project owner and task assignee."""

    instances_created = 0

    def __init__(self, name, email="", id=None, project_ids=None):
        """Initialize a user and their owned project ID collection."""
        super().__init__(name, email)
        self.id = id or str(uuid4())
        self.project_ids = list(project_ids or [])
        User.instances_created += 1

    def add_project(self, project_id):
        """Add a project ID without introducing a duplicate relationship."""
        if project_id not in self.project_ids:
            self.project_ids.append(project_id)

    @classmethod
    def find(cls, users, reference):
        """Return users matching a name, email address, or ID."""
        return [
            user
            for user in users
            if reference in (user.id, user.name)
            or (user.email and reference == user.email)
        ]

    def to_dict(self):
        """Serialize this user and their project relationships."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "project_ids": list(self.project_ids),
        }

    @classmethod
    def from_dict(cls, data):
        """Create a user from a serialized mapping."""
        return cls(**data)

    def __str__(self):
        """Format the user for human-readable CLI output."""
        email = f" <{self.email}>" if self.email else ""
        return f"{self.name}{email} [{self.id}]"

    def __repr__(self):
        """Return a developer-oriented representation of the user."""
        return f"User(name={self.name!r}, email={self.email!r}, id={self.id!r})"
