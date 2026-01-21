"""
ClickUp API Client

Creates projects (folders) and tasks in ClickUp.
Reference: https://developer.clickup.com/reference

ClickUp Hierarchy:
- Workspace (team)
  - Space
    - Folder (we use this as "project")
      - List (container for tasks)
        - Task

Authentication: Personal API token or OAuth2
Rate limits: 100 req/sec per workspace, 1000 req/15min per IP
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

import requests

from src.pm.schemas import (
    CreatedProject,
    CreatedTask,
    ProjectTemplate,
    TaskPriority,
    TaskTemplate,
    get_template_for_service,
)

logger = logging.getLogger(__name__)


class ClickUpClient:
    """
    ClickUp API Client for project and task management.

    Usage:
        client = ClickUpClient(api_token="pk_...")

        # Create project from deal data
        project = client.create_project_from_deal(
            space_id="12345",
            client_name="Acme Corp",
            service_type="WEB_B2B",
            owner_email="owner@agency.com",
            deal_url="https://hubspot.com/deal/123",
        )

        print(f"Created: {project.folder_name}")
        print(f"URL: {project.url}")
        print(f"Tasks: {len(project.tasks_created)}")
    """

    BASE_URL = "https://api.clickup.com/api/v2"

    def __init__(self, api_token: str):
        """
        Initialize ClickUp client.

        Args:
            api_token: ClickUp personal API token (starts with pk_)
                Get from: ClickUp > Settings > Apps > API Token
        """
        if not api_token:
            raise ValueError(
                "ClickUp API token is required. "
                "Get it from ClickUp Settings > Apps > API Token"
            )

        self.api_token = api_token
        self._session = requests.Session()
        self._session.headers.update({
            "Authorization": api_token,
            "Content-Type": "application/json",
        })

        # Cache for user ID lookups
        self._user_cache: dict[str, str] = {}

    def _get(self, endpoint: str, params: dict = None) -> dict:
        """Make GET request to ClickUp API."""
        url = f"{self.BASE_URL}{endpoint}"
        response = self._session.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.json()

    def _post(self, endpoint: str, data: dict = None) -> dict:
        """Make POST request to ClickUp API."""
        url = f"{self.BASE_URL}{endpoint}"
        response = self._session.post(url, json=data, timeout=30)
        response.raise_for_status()
        return response.json()

    def _put(self, endpoint: str, data: dict = None) -> dict:
        """Make PUT request to ClickUp API."""
        url = f"{self.BASE_URL}{endpoint}"
        response = self._session.put(url, json=data, timeout=30)
        response.raise_for_status()
        return response.json()

    # =========================================================================
    # Health & Discovery
    # =========================================================================

    def health_check(self) -> bool:
        """Verify API connectivity by fetching authorized user."""
        try:
            result = self._get("/user")
            user = result.get("user", {})
            logger.info(f"ClickUp health check passed: {user.get('username')}")
            return True
        except requests.RequestException as e:
            logger.error(f"ClickUp health check failed: {e}")
            return False

    def get_workspaces(self) -> list[dict]:
        """Get all workspaces (teams) the user has access to."""
        result = self._get("/team")
        return result.get("teams", [])

    def get_spaces(self, workspace_id: str) -> list[dict]:
        """Get all spaces in a workspace."""
        result = self._get(f"/team/{workspace_id}/space")
        return result.get("spaces", [])

    def get_folders(self, space_id: str) -> list[dict]:
        """Get all folders in a space."""
        result = self._get(f"/space/{space_id}/folder")
        return result.get("folders", [])

    def get_lists(self, folder_id: str) -> list[dict]:
        """Get all lists in a folder."""
        result = self._get(f"/folder/{folder_id}/list")
        return result.get("lists", [])

    def get_workspace_members(self, workspace_id: str) -> list[dict]:
        """Get all members in a workspace."""
        result = self._get(f"/team/{workspace_id}/member")
        return result.get("members", [])

    # =========================================================================
    # User Resolution
    # =========================================================================

    def resolve_user_id(self, workspace_id: str, email: str) -> Optional[str]:
        """
        Resolve email to ClickUp user ID.

        Args:
            workspace_id: Workspace to search in
            email: User's email address

        Returns:
            User ID if found, None otherwise
        """
        # Check cache first
        cache_key = f"{workspace_id}:{email}"
        if cache_key in self._user_cache:
            return self._user_cache[cache_key]

        try:
            # Fetch members and search
            members = self.get_workspace_members(workspace_id)
            for member in members:
                user = member.get("user", {})
                if user.get("email", "").lower() == email.lower():
                    user_id = str(user.get("id"))
                    self._user_cache[cache_key] = user_id
                    return user_id

            logger.warning(f"Could not find ClickUp user for email: {email}")
        except requests.RequestException as e:
            logger.warning(f"Could not fetch workspace members (may need higher permissions): {e}")

        return None

    # =========================================================================
    # Project Creation
    # =========================================================================

    def create_folder(
        self,
        space_id: str,
        name: str,
    ) -> dict:
        """Create a folder in a space."""
        data = {"name": name}
        return self._post(f"/space/{space_id}/folder", data)

    def create_list(
        self,
        folder_id: str,
        name: str,
    ) -> dict:
        """Create a list in a folder."""
        data = {"name": name}
        return self._post(f"/folder/{folder_id}/list", data)

    def create_task(
        self,
        list_id: str,
        name: str,
        description: str = "",
        priority: Optional[int] = None,
        due_date: Optional[datetime] = None,
        assignees: Optional[list[str]] = None,
        tags: Optional[list[str]] = None,
    ) -> dict:
        """
        Create a task in a list.

        Args:
            list_id: ClickUp list ID
            name: Task name
            description: Task description (supports markdown)
            priority: 1=Urgent, 2=High, 3=Normal, 4=Low
            due_date: Due date/time
            assignees: List of user IDs to assign
            tags: List of tag names

        Returns:
            Created task data
        """
        data = {
            "name": name,
            "description": description,
        }

        if priority:
            data["priority"] = priority

        if due_date:
            # ClickUp expects milliseconds since epoch
            data["due_date"] = int(due_date.timestamp() * 1000)

        if assignees:
            data["assignees"] = assignees

        if tags:
            data["tags"] = tags

        return self._post(f"/list/{list_id}/task", data)

    def update_task(
        self,
        task_id: str,
        description: Optional[str] = None,
        name: Optional[str] = None,
    ) -> dict:
        """
        Update an existing task.

        Args:
            task_id: ClickUp task ID
            description: New description (supports markdown)
            name: New task name

        Returns:
            Updated task data
        """
        data = {}
        if description is not None:
            data["description"] = description
        if name is not None:
            data["name"] = name

        return self._put(f"/task/{task_id}", data)

    def add_links_to_task(
        self,
        task_id: str,
        links: dict[str, str],
    ) -> dict:
        """
        Add resource links to a task's description.

        Args:
            task_id: ClickUp task ID
            links: Dict of {label: url} to add

        Returns:
            Updated task data
        """
        # Get current task to preserve existing description
        task = self._get(f"/task/{task_id}")
        current_desc = task.get("description", "")

        # Build links section
        links_section = "\n\n---\n**Linked Resources:**\n"
        for label, url in links.items():
            links_section += f"- [{label}]({url})\n"

        # Append to description
        new_desc = current_desc + links_section

        return self.update_task(task_id, description=new_desc)

    def create_project_from_deal(
        self,
        space_id: str,
        workspace_id: str,
        client_name: str,
        service_type: str,
        owner_email: Optional[str] = None,
        deal_url: Optional[str] = None,
        deal_amount: Optional[float] = None,
    ) -> CreatedProject:
        """
        Create a complete project structure from deal data.

        Creates:
        1. Folder (named after client + service type)
        2. List within folder for tasks
        3. Initial tasks from service type template

        Args:
            space_id: ClickUp space to create in
            workspace_id: Workspace ID (for user resolution)
            client_name: Client/company name
            service_type: ServiceType enum value
            owner_email: Project owner email (for assignment)
            deal_url: Link back to CRM deal
            deal_amount: Deal value (for reference in description)

        Returns:
            CreatedProject with folder, list, and tasks info
        """
        logger.info(f"Creating ClickUp project for {client_name} ({service_type})")

        # Get template for service type
        template = get_template_for_service(service_type)

        # Render names
        folder_name = template.render_name(
            client_name=client_name,
            service_type=service_type,
        )

        description = template.render_description(client_name=client_name)
        if deal_url:
            description += f"\n\nCRM Deal: {deal_url}"
        if deal_amount:
            description += f"\nDeal Value: ${deal_amount:,.2f}"

        # 1. Create folder
        folder = self.create_folder(space_id, folder_name)
        folder_id = folder.get("id")
        logger.info(f"Created folder: {folder_name} ({folder_id})")

        # 2. Create main list
        list_name = "Tasks"
        task_list = self.create_list(folder_id, list_name)
        list_id = task_list.get("id")
        logger.info(f"Created list: {list_name} ({list_id})")

        # 3. Resolve owner user ID
        owner_user_id = None
        if owner_email:
            owner_user_id = self.resolve_user_id(workspace_id, owner_email)

        # 4. Create tasks from template
        created_tasks = []
        start_date = datetime.utcnow()

        for task_template in template.tasks:
            # Calculate due date
            due_date = None
            if task_template.due_days_offset:
                due_date = start_date + timedelta(days=task_template.due_days_offset)

            # Determine assignees
            assignees = []
            if owner_user_id:
                assignees.append(owner_user_id)

            try:
                task = self.create_task(
                    list_id=list_id,
                    name=task_template.name,
                    description=task_template.description,
                    priority=task_template.priority.value if task_template.priority else None,
                    due_date=due_date,
                    assignees=assignees if assignees else None,
                    tags=task_template.tags if task_template.tags else None,
                )

                created_tasks.append(CreatedTask(
                    task_id=task.get("id"),
                    name=task.get("name"),
                    url=task.get("url", ""),
                    list_id=list_id,
                    status=task.get("status", {}).get("status", ""),
                ))

                logger.info(f"Created task: {task_template.name}")

            except requests.RequestException as e:
                logger.error(f"Failed to create task '{task_template.name}': {e}")

        # Build project URL
        project_url = f"https://app.clickup.com/{workspace_id}/v/f/{folder_id}"

        return CreatedProject(
            folder_id=folder_id,
            folder_name=folder_name,
            list_id=list_id,
            list_name=list_name,
            url=project_url,
            tasks_created=created_tasks,
        )

    def create_onboarding_task(
        self,
        list_id: str,
        client_name: str,
        booking_url: Optional[str] = None,
        due_days: int = 3,
        assignee_id: Optional[str] = None,
    ) -> CreatedTask:
        """
        Create an onboarding call task with booking link.

        Args:
            list_id: ClickUp list ID to create task in
            client_name: Client name for task title
            booking_url: Calendly or other booking link
            due_days: Days from now for due date
            assignee_id: User ID to assign task to

        Returns:
            CreatedTask with task info
        """
        task_name = f"Onboarding Call - {client_name}"

        # Build description with booking link
        description = f"""Schedule and complete the onboarding/discovery call with {client_name}.

**Objectives:**
- Understand client's business and goals
- Gather requirements for the project
- Set expectations and timeline
- Answer client questions

"""
        if booking_url:
            description += f"""**Booking Link:**
[Schedule Onboarding Call]({booking_url})

Share this link with the client to book a call.
"""

        # Calculate due date
        due_date = datetime.utcnow() + timedelta(days=due_days)

        # Create the task
        task = self.create_task(
            list_id=list_id,
            name=task_name,
            description=description,
            priority=2,  # High priority
            due_date=due_date,
            assignees=[assignee_id] if assignee_id else None,
            tags=["onboarding"],
        )

        logger.info(f"Created onboarding task: {task_name}")

        return CreatedTask(
            task_id=task.get("id"),
            name=task.get("name"),
            url=task.get("url", ""),
            list_id=list_id,
            status=task.get("status", {}).get("status", ""),
        )


# =============================================================================
# Factory function
# =============================================================================

def create_clickup_client(api_token: str = None) -> ClickUpClient:
    """
    Create ClickUp client from config or explicit token.

    Args:
        api_token: Optional explicit token (uses config if not provided)

    Returns:
        Configured ClickUpClient instance
    """
    from src.config import CLICKUP_API_TOKEN

    token = api_token or CLICKUP_API_TOKEN
    if not token:
        raise ValueError(
            "CLICKUP_API_TOKEN not configured. "
            "Set it in .env or pass explicitly."
        )

    return ClickUpClient(api_token=token)
