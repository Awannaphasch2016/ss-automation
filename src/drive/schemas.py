"""
Google Drive Folder Schemas

Defines folder structure templates for client projects.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FolderTemplate:
    """Template for a folder to create."""
    name: str
    subfolders: list["FolderTemplate"] = field(default_factory=list)


@dataclass
class FolderStructure:
    """Result of creating a folder structure."""
    root_folder_id: str
    root_folder_name: str
    url: str
    subfolders: dict[str, str] = field(default_factory=dict)  # name -> folder_id


# =============================================================================
# Folder Templates by Service Type
# =============================================================================

def _base_client_template() -> list[FolderTemplate]:
    """Base folders every client project needs."""
    return [
        FolderTemplate(name="01 - Briefs & Requirements"),
        FolderTemplate(name="02 - Strategy & Planning"),
        FolderTemplate(name="03 - Assets", subfolders=[
            FolderTemplate(name="Brand Assets"),
            FolderTemplate(name="Images"),
            FolderTemplate(name="Videos"),
            FolderTemplate(name="Documents"),
        ]),
        FolderTemplate(name="04 - Deliverables"),
        FolderTemplate(name="05 - Reports & Analytics"),
        FolderTemplate(name="06 - Communication"),
    ]


def _web_b2b_template() -> list[FolderTemplate]:
    """Folder structure for B2B website projects."""
    base = _base_client_template()
    # Add web-specific folders
    base.insert(3, FolderTemplate(name="03a - Design", subfolders=[
        FolderTemplate(name="Wireframes"),
        FolderTemplate(name="Mockups"),
        FolderTemplate(name="Final Designs"),
    ]))
    base.insert(4, FolderTemplate(name="03b - Development", subfolders=[
        FolderTemplate(name="Specifications"),
        FolderTemplate(name="Code Exports"),
    ]))
    return base


def _leadgen_funnel_template() -> list[FolderTemplate]:
    """Folder structure for lead generation funnel projects."""
    base = _base_client_template()
    # Add funnel-specific folders
    base.insert(3, FolderTemplate(name="03a - Funnel Design", subfolders=[
        FolderTemplate(name="Landing Pages"),
        FolderTemplate(name="Email Sequences"),
        FolderTemplate(name="Ad Creatives"),
    ]))
    base.insert(4, FolderTemplate(name="03b - Integrations", subfolders=[
        FolderTemplate(name="CRM Setup"),
        FolderTemplate(name="Automation Flows"),
    ]))
    return base


def _new_business_template() -> list[FolderTemplate]:
    """Folder structure for new business projects (generic)."""
    return _base_client_template()


def _default_template() -> list[FolderTemplate]:
    """Default folder structure for unknown service types."""
    return _base_client_template()


# =============================================================================
# Template Registry
# =============================================================================

_TEMPLATE_REGISTRY: dict[str, callable] = {
    "WEB_B2B": _web_b2b_template,
    "LEADGEN_FUNNEL": _leadgen_funnel_template,
    "NEW_BUSINESS": _new_business_template,
    "RECRUITING": _default_template,
    "ECOMMERCE": _default_template,
    "BRANDING": _default_template,
    "CONSULTING": _default_template,
    "UNKNOWN": _default_template,
}


def get_folder_template(service_type: str) -> list[FolderTemplate]:
    """
    Get folder template for a service type.

    Args:
        service_type: ServiceType enum value (e.g., "WEB_B2B")

    Returns:
        List of FolderTemplate defining the folder structure
    """
    template_fn = _TEMPLATE_REGISTRY.get(service_type, _default_template)
    return template_fn()
