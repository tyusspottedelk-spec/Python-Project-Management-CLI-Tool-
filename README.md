# Project Management CLI

## Project overview

Project Management CLI is a Python command-line tool for managing a small development team's users, projects, and tasks. It uses object-oriented `User`, `Project`, and `Task` models, stores records and their relationships in JSON, and provides an optional AI-generated project summary.

The relationship model is one-to-many: a user can own multiple projects, and each project can contain multiple tasks. Each task belongs to one project and can be assigned to one user.

## Features

- Create and list users. Email addresses are optional.
- Create, list, and edit projects, including their descriptions and due dates.
- Create, list, edit, assign, and complete tasks.
- Validate project/task relationships and ISO-formatted due dates.
- Persist data to JSON, with atomic file replacement and clear errors for malformed files.
- Generate a project progress summary and next-step recommendation through an OpenAI-compatible chat-completions service.

## Setup

Requires Python 3.9 or later.

1. Clone the repository and change into its directory.
2. Optionally create and activate a virtual environment:

   ```sh
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows PowerShell, activate it with `.venv\Scripts\Activate.ps1`.
3. Install dependencies:

   ```sh
   python -m pip install -r requirements.txt
   ```

`requests` is the external HTTP client used by the reusable AI client. No API credentials are required for normal user, project, or task commands.

## Running the CLI

Run commands from the repository directory using `python main.py`. By default, data is stored in `data/project_data.json`, created when the first change is saved. To use another file, place the global `--data PATH` option before the subcommand.

```sh
python main.py --data ./team.json list-users
```

Use `python main.py --help` for the command list and `python main.py COMMAND --help` for a command's options.

## Example commands

```sh
python main.py add-user --name "Alex" --email "alex@example.com"
python main.py add-project --user "Alex" --title "CLI Tool" --description "Build project tracker" --due-date 2026-12-31
python main.py add-task --project "CLI Tool" --title "Implement add-task" --assigned-to "Alex"
python main.py list-projects --user "Alex"
python main.py list-tasks --project "CLI Tool"
python main.py edit-task --project "CLI Tool" --task "Implement add-task" --status in_progress
python main.py complete-task --project "CLI Tool" --task "Implement add-task"
python main.py summarize-project --project "CLI Tool"
```

Available commands are `add-user`, `list-users`, `add-project`, `list-projects`, `edit-project`, `add-task`, `list-tasks`, `edit-task`, `complete-task`, and `summarize-project`. User references may be names, emails, or IDs; project and task references may be titles or IDs. Ambiguous references produce an error that includes the matching IDs. Task statuses are `todo`, `in_progress`, or `done`. Use `--assigned-to none` with `edit-task` to clear an assignment. Project due dates use `YYYY-MM-DD`; pass an empty `--due-date ""` value to `edit-project` to clear a date.

## External service / AI client

The reusable `AIClient` in `services/ai_client.py` sends the project's title, description, due date, and task statuses to an OpenAI-compatible chat-completions endpoint. It returns a concise summary and next-step recommendation. The CLI reports a readable error if the key is missing or the service request fails.

Set the API key before using `summarize-project`:

```sh
export PROJECT_MANAGER_API_KEY="your-api-key"
```

The following environment variables are optional; the defaults target OpenAI:

```sh
export PROJECT_MANAGER_API_URL="https://api.openai.com/v1"
export PROJECT_MANAGER_MODEL="gpt-4o-mini"
```

The API URL should be the service's API base URL; the client appends `/chat/completions`. Keep API keys out of source control and do not put them in the JSON data file.

## File structure

```text
main.py                    argparse entry point and CLI dispatch
models/
  person.py                shared person base class
  user.py                  user model and user/project relationship
  project.py               project model and project/task relationship
  task.py                  task status and assignment model
services/
  project_service.py       project-management operations and validation
  storage_service.py       JSON loading, validation, and atomic saving
  ai_client.py             reusable external summary client
utils/
  formatters.py            human-readable output formatters
data/
  project_data.json        default data file, created at runtime
tests/
  test_project_management.py
requirements.txt           external Python dependencies
```

## Tests

Run the unit tests with:

```sh
python -m unittest discover -s tests -v
```

## Known issues and limitations

- The JSON file is intended for a single local CLI user; simultaneous writes from multiple processes are not coordinated.
- The tool has no authentication or role-based access control. Anyone with access to the data file can modify it.
- Each task has one project and at most one assignee. There is no task sharing across projects, multiple-contributor tracking, task deletion, or user/project deletion.
- The summary command requires network access and a compatible API key. Model and endpoint compatibility depend on the configured service; generated summaries may be incomplete or inaccurate.
