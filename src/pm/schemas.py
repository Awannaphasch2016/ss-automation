"""
PM Tool Schemas

Defines data models for project and task creation.
These schemas are PM-tool-agnostic - they represent the canonical format
used by the automation system.

Reference: task-20260117-004 (Auto1: Create project in PM tool from template)
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class TaskPriority(int, Enum):
    """Task priority levels (ClickUp uses 1-4, we use same)."""
    URGENT = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4


class TaskStatus(str, Enum):
    """Common task statuses across PM tools."""
    TODO = "to do"
    IN_PROGRESS = "in progress"
    REVIEW = "review"
    DONE = "done"


@dataclass
class TaskTemplate:
    """
    Template for creating a task.

    Used to define standard tasks that should be created
    for each project based on service type.
    """
    name: str
    description: str = ""
    priority: TaskPriority = TaskPriority.NORMAL
    due_days_offset: Optional[int] = None  # Days from project start
    assignee_email: Optional[str] = None  # Will be resolved to user ID
    tags: list[str] = field(default_factory=list)
    checklist_items: list[str] = field(default_factory=list)


@dataclass
class ProjectTemplate:
    """
    Template for creating a project/folder in PM tool.

    Defines the structure and initial tasks for a service type.
    """
    name_pattern: str  # e.g., "{client_name} - {service_type}"
    description_pattern: str = ""
    color: str = "#7B68EE"  # Default purple
    tasks: list[TaskTemplate] = field(default_factory=list)

    def render_name(self, client_name: str, service_type: str, **kwargs) -> str:
        """Render the project name from pattern."""
        return self.name_pattern.format(
            client_name=client_name,
            service_type=service_type,
            **kwargs
        )

    def render_description(self, **kwargs) -> str:
        """Render the project description from pattern."""
        return self.description_pattern.format(**kwargs)


@dataclass
class CreatedTask:
    """Result of creating a task in PM tool."""
    task_id: str
    name: str
    url: str
    list_id: str
    status: str


@dataclass
class CreatedProject:
    """
    Result of creating a project in PM tool.

    In ClickUp terms:
    - folder_id: The Folder created for this project
    - list_id: The main List within the folder for tasks
    """
    folder_id: str
    folder_name: str
    list_id: str
    list_name: str
    url: str
    tasks_created: list[CreatedTask] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)


# =============================================================================
# Service Type Templates
# =============================================================================

def get_template_for_service(service_type: str) -> ProjectTemplate:
    """
    Get project template based on service type.

    Args:
        service_type: ServiceType enum value (e.g., "WEB_B2B")

    Returns:
        ProjectTemplate with appropriate tasks and structure
    """
    templates = {
        "WEB_B2B": ProjectTemplate(
            name_pattern="{client_name} - Website",
            description_pattern="B2B Website project for {client_name}",
            color="#4169E1",  # Royal blue
            tasks=[
                TaskTemplate(
                    name="Kickoff call",
                    description="Schedule and conduct project kickoff call",
                    priority=TaskPriority.HIGH,
                    due_days_offset=3,
                    tags=["kickoff"],
                ),
                TaskTemplate(
                    name="Collect brand assets",
                    description="Request logo, colors, fonts, images from client",
                    priority=TaskPriority.HIGH,
                    due_days_offset=5,
                    tags=["assets"],
                    checklist_items=[
                        "Logo (SVG/PNG)",
                        "Brand colors",
                        "Fonts",
                        "Product images",
                        "Team photos",
                    ],
                ),
                TaskTemplate(
                    name="Sitemap & wireframes",
                    description="Create sitemap and wireframe mockups",
                    priority=TaskPriority.NORMAL,
                    due_days_offset=10,
                    tags=["design"],
                ),
                TaskTemplate(
                    name="Design mockups",
                    description="Create high-fidelity design mockups",
                    priority=TaskPriority.NORMAL,
                    due_days_offset=15,
                    tags=["design"],
                ),
                TaskTemplate(
                    name="Development",
                    description="Build the website",
                    priority=TaskPriority.NORMAL,
                    due_days_offset=25,
                    tags=["dev"],
                ),
                TaskTemplate(
                    name="QA & Launch",
                    description="Testing and go-live",
                    priority=TaskPriority.HIGH,
                    due_days_offset=30,
                    tags=["qa", "launch"],
                ),
            ],
        ),
        "LEADGEN_FUNNEL": ProjectTemplate(
            name_pattern="{client_name} - Lead Gen Funnel",
            description_pattern="Lead generation funnel for {client_name}",
            color="#32CD32",  # Lime green
            tasks=[
                TaskTemplate(
                    name="Kickoff call",
                    priority=TaskPriority.HIGH,
                    due_days_offset=3,
                ),
                TaskTemplate(
                    name="Offer & messaging strategy",
                    priority=TaskPriority.HIGH,
                    due_days_offset=5,
                ),
                TaskTemplate(
                    name="Landing page design",
                    priority=TaskPriority.NORMAL,
                    due_days_offset=10,
                ),
                TaskTemplate(
                    name="Email sequence setup",
                    priority=TaskPriority.NORMAL,
                    due_days_offset=12,
                ),
                TaskTemplate(
                    name="Ads creative",
                    priority=TaskPriority.NORMAL,
                    due_days_offset=14,
                ),
                TaskTemplate(
                    name="Launch & optimize",
                    priority=TaskPriority.HIGH,
                    due_days_offset=18,
                ),
            ],
        ),
        "NEW_BUSINESS": ProjectTemplate(
            name_pattern="{client_name} - New Business",
            description_pattern="New business project for {client_name}",
            color="#FFD700",  # Gold
            tasks=[
                TaskTemplate(
                    name="Discovery call",
                    priority=TaskPriority.HIGH,
                    due_days_offset=2,
                ),
                TaskTemplate(
                    name="Proposal creation",
                    priority=TaskPriority.HIGH,
                    due_days_offset=5,
                ),
                TaskTemplate(
                    name="Contract & onboarding",
                    priority=TaskPriority.NORMAL,
                    due_days_offset=7,
                ),
            ],
        ),
    }

    # Default template for unknown service types
    default = ProjectTemplate(
        name_pattern="{client_name} - Project",
        description_pattern="Project for {client_name}",
        color="#808080",  # Gray
        tasks=[
            TaskTemplate(
                name="Kickoff call",
                priority=TaskPriority.HIGH,
                due_days_offset=3,
            ),
            TaskTemplate(
                name="Project planning",
                priority=TaskPriority.NORMAL,
                due_days_offset=5,
            ),
            TaskTemplate(
                name="Execution",
                priority=TaskPriority.NORMAL,
                due_days_offset=15,
            ),
            TaskTemplate(
                name="Delivery",
                priority=TaskPriority.HIGH,
                due_days_offset=20,
            ),
        ],
    )

    return templates.get(service_type, default)
