"""
Project Management Tool Integration Module

Handles project and task creation in PM tools.
Currently supports: ClickUp
"""

from src.pm.clickup_client import ClickUpClient, create_clickup_client
from src.pm.schemas import (
    ProjectTemplate,
    TaskTemplate,
    CreatedProject,
    CreatedTask,
)

__all__ = [
    "ClickUpClient",
    "create_clickup_client",
    "ProjectTemplate",
    "TaskTemplate",
    "CreatedProject",
    "CreatedTask",
]
