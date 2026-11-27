def format_user(user):
    """Format a user for display in CLI output."""
    return str(user)


def format_project(project):
    """Format a project for display in CLI output."""
    return str(project)


def format_task(task, users):
    """Format a task with its assignee name and optional description."""
    assignee = next((user.name for user in users if user.id == task.assigned_to), "unassigned")
    details = f"; {task.description}" if task.description else ""
    return f"{task} - assigned to: {assignee}{details}"
