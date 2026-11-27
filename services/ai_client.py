import os

import requests


class AIClientError(Exception):
    """Raised when the external AI summary service fails."""


class AIClient:
    """Call an OpenAI-compatible chat-completions service."""

    def __init__(self, api_key=None, base_url=None, model=None, timeout=30):
        """Configure endpoint credentials, model, and request timeout."""
        self.api_key = api_key or os.environ.get("PROJECT_MANAGER_API_KEY")
        self.base_url = (
            base_url or os.environ.get("PROJECT_MANAGER_API_URL", "https://api.openai.com/v1")
        ).rstrip("/")
        self.model = model or os.environ.get("PROJECT_MANAGER_MODEL", "gpt-4o-mini")
        self.timeout = timeout

    def summarize_project(self, project, tasks):
        """Send structured project progress and return the generated summary."""
        if not self.api_key:
            raise AIClientError("Set PROJECT_MANAGER_API_KEY to use project summaries.")
        task_lines = [
            f"- {task.title}: {task.status}" for task in tasks
        ] or ["(no tasks)"]
        prompt = (
            f"Project: {project.title}\n"
            f"Description: {project.description or '(none)'}\n"
            f"Due date: {project.due_date or '(not set)'}\n"
            f"Tasks:\n" + "\n".join(task_lines)
        )
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "Summarize project progress and recommend practical next steps.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            result = response.json()
        except requests.RequestException as error:
            detail = ""
            if error.response is not None:
                detail = f": {error.response.text}"
            raise AIClientError(f"Project summary service request failed{detail}.") from error
        except ValueError as error:
            raise AIClientError("Project summary service returned invalid JSON.") from error

        try:
            return result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise AIClientError("Project summary service response did not contain a summary.") from error
