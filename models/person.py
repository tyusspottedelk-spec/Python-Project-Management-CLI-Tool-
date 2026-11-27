class Person:
    """Base class for people who participate in project work."""

    instances_created = 0

    def __init__(self, name, email=""):
        """Create a person with a validated name and optional email."""
        self.name = name
        self.email = email
        Person.instances_created += 1

    @property
    def name(self):
        """Return the person's display name."""
        return self._name

    @name.setter
    def name(self, value):
        """Set a non-empty display name."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Name cannot be empty.")
        self._name = value.strip()

    @property
    def email(self):
        """Return the person's email address."""
        return self._email

    @email.setter
    def email(self, value):
        """Set the person's email address."""
        if not isinstance(value, str):
            raise ValueError("Email must be text.")
        self._email = value.strip()
