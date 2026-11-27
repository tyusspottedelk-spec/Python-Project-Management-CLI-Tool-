#!/usr/bin/env python3
import argparse
import sys

from services import ProjectManagementError, ProjectManagementService, StorageService
from services.ai_client import AIClient, AIClientError
from utils import format_project, format_task, format_user


def build_parser():
    """Create the argument parser and all supported CLI subcommands."""
    parser = argparse.ArgumentParser(
        description="Manage team users, projects, and tasks."
    )
    parser.add_argument(
        "--data",
        default="data/project_data.json",
        help="JSON data file (default: data/project_data.json)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("add-user", help="Create a user")
    command.add_argument("--name", required=True)
    command.add_argument("--email", default="")

    commands.add_parser("list-users", help="List all users")

    command = commands.add_parser("add-project", help="Create a project for a user")
    command.add_argument("--user", required=True)
    command.add_argument("--title", required=True)
    command.add_argument("--description", default="")
    command.add_argument("--due-date", help="Due date in YYYY-MM-DD format")

    command = commands.add_parser("list-projects", help="List a user's projects")
    command.add_argument("--user", required=True)

    command = commands.add_parser("edit-project", help="Update project details")
    command.add_argument("--project", required=True)
    command.add_argument("--title", dest="new_title")
    command.add_argument("--description")
    command.add_argument("--due-date", help="New YYYY-MM-DD date, or empty to clear")

    command = commands.add_parser("add-task", help="Create a task in a project")
    command.add_argument("--project", required=True)
    command.add_argument("--title", required=True)
    command.add_argument("--description", default="")
    command.add_argument("--assigned-to")

    command = commands.add_parser("list-tasks", help="List tasks in a project")
    command.add_argument("--project", required=True)

    command = commands.add_parser("edit-task", help="Update task details")
    command.add_argument("--project", required=True)
    command.add_argument("--task", required=True)
    command.add_argument("--title", dest="new_title")
    command.add_argument("--status", choices=("todo", "in_progress", "done"))
    command.add_argument("--assigned-to", help="User name/email/ID, or 'none' to unassign")

    command = commands.add_parser("complete-task", help="Mark a task done")
    command.add_argument("--project", required=True)
    command.add_argument("--task", required=True)

    command = commands.add_parser("summarize-project", help="Generate an AI project summary")
    command.add_argument("--project", required=True)
    return parser


def _show(items, formatter, empty_message):
    """Print formatted records or a message when the collection is empty."""
    if not items:
        print(empty_message)
        return
    for item in items:
        print(formatter(item))


def main(argv=None):
    """Parse CLI arguments, dispatch commands, and report expected errors."""
    args = build_parser().parse_args(argv)
    try:
        manager = ProjectManagementService(StorageService(args.data))
        if args.command == "add-user":
            user = manager.add_user(args.name, args.email)
            print(f"Added user {format_user(user)}")
        elif args.command == "list-users":
            _show(manager.list_users(), format_user, "No users found.")
        elif args.command == "add-project":
            project = manager.add_project(
                args.user, args.title, args.description, args.due_date
            )
            print(f"Added project {format_project(project)}")
        elif args.command == "list-projects":
            _show(manager.list_projects(args.user), format_project, "No projects found.")
        elif args.command == "edit-project":
            project = manager.edit_project(
                args.project, args.new_title, args.description, args.due_date
            )
            print(f"Updated project {format_project(project)}")
        elif args.command == "add-task":
            task = manager.add_task(
                args.project, args.title, args.description, args.assigned_to
            )
            print(f"Added task {task.title} [{task.id}]")
        elif args.command == "list-tasks":
            _show(
                manager.list_tasks(args.project),
                lambda task: format_task(task, manager.users),
                "No tasks found.",
            )
        elif args.command == "edit-task":
            task = manager.edit_task(
                args.project, args.task, args.new_title, args.status, args.assigned_to
            )
            print(f"Updated task {task.title} [{task.id}]")
        elif args.command == "complete-task":
            task = manager.complete_task(args.project, args.task)
            print(f"Marked task {task.title} as done.")
        elif args.command == "summarize-project":
            project = manager.project(args.project)
            print(AIClient().summarize_project(project, manager.list_tasks(project.id)))
    except (ProjectManagementError, AIClientError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
