---
name: beautify-workflow
description: Add visual organization to n8n workflows for client presentations using sticky notes and node positioning
domain: n8n
tuple_binding:
  slot: Strategy
  effect: plan
local_check: "Workflow has section sticky notes and organized node layout"
entities:
  - n8n_workflow
  - sticky_note
  - node_position
  - section_group
relations:
  - workflow_contains_nodes
  - sticky_note_groups_nodes
  - section_precedes_section
---

# /beautify-workflow - Visual Workflow Organization

**Purpose**: Add visual organization to n8n workflows for client presentations

**Slot**: Strategy (planning visual layout)
**Effect**: Adds sticky notes and organizes node positions

---

## Quick Reference

```bash
/beautify-workflow WF-09           # Beautify by workflow name pattern
/beautify-workflow 61qxAjTDrUCeELc2 # Beautify by workflow ID
/beautify-workflow all              # Beautify all SS-Automation workflows
```

---

## What It Does

1. **Analyzes** workflow structure to detect logical sections
2. **Adds** section sticky notes behind node groups
3. **Organizes** node positions into visual lanes
4. **Documents** workflow purpose via overview sticky note

---

## Section Detection Algorithm

### Step 1: Identify Section Boundaries

Analyze node flow to detect natural breakpoints:

```
Trigger/Webhook → INPUT section
IF/Switch nodes → BRANCHING section
HTTP Request → API section
Code nodes → PROCESSING section
Slack/Email → NOTIFICATION section
Final Set/Code → OUTPUT section
```

### Step 2: Assign Nodes to Sections

```python
sections = {
    "input": [],      # Trigger, validation, initial setup
    "processing": [], # Code, Set, transformation nodes
    "api": [],        # HTTP Request, external calls
    "branching": [],  # IF, Switch, Merge nodes
    "notification": [], # Slack, Email, etc.
    "output": []      # Final result preparation
}
```

### Step 3: Create Sticky Notes

For each detected section with 2+ nodes:

```python
sticky_note = {
    "name": f"{section_emoji} {section_title}",
    "type": "n8n-nodes-base.stickyNote",
    "position": [section_x - 50, section_y - 50],  # Behind nodes
    "parameters": {
        "content": f"## {section_title}\n\n{section_description}",
        "width": section_width + 100,
        "height": section_height + 100,
        "color": section_color  # 1-5
    }
}
```

---

## Section Templates

### Overview Sticky (Always First)

```markdown
## {Workflow Name}

**Purpose**: {one-line description}

**Trigger**: {trigger type}
**Output**: {what it produces}

---
Last updated: {date}
```

**Color**: 1 (yellow) - workflow overview
**Position**: Top-left, spanning width

### Input Section

```markdown
## 📥 Input

Receives and validates incoming data.
```

**Color**: 2 (green) - data entry
**Position**: Left side

### Processing Section

```markdown
## ⚙️ Processing

Transforms and enriches data.
```

**Color**: 3 (blue) - transformation
**Position**: Center-left

### API Section

```markdown
## 🌐 API Calls

External service integrations.
```

**Color**: 4 (purple) - external
**Position**: Center

### Branching Section

```markdown
## 🔀 Routing

Conditional logic and path selection.
```

**Color**: 5 (gray) - decision
**Position**: Variable (where branches occur)

### Notification Section

```markdown
## 📬 Notifications

Alerts and status updates.
```

**Color**: 2 (green) - side effect
**Position**: Right side

### Output Section

```markdown
## 📤 Output

Final result preparation and return.
```

**Color**: 3 (blue) - result
**Position**: Far right

---

## Implementation

### Full Beautify Operation

```python
def beautify_workflow(workflow_id: str):
    """Add visual organization to an n8n workflow."""

    # 1. Get current workflow
    workflow = n8n_get_workflow(id=workflow_id, mode="full")
    nodes = workflow["data"]["nodes"]

    # 2. Remove existing sticky notes (clean slate)
    sticky_names = [n["name"] for n in nodes
                   if n["type"] == "n8n-nodes-base.stickyNote"]

    operations = []
    for name in sticky_names:
        operations.append({
            "type": "removeNode",
            "nodeName": name
        })

    # 3. Analyze and classify nodes
    sections = classify_nodes(nodes)

    # 4. Calculate positions for each section
    layout = calculate_section_layout(sections)

    # 5. Add overview sticky note
    operations.append({
        "type": "addNode",
        "node": create_overview_sticky(workflow, layout)
    })

    # 6. Add section sticky notes
    for section_name, section_data in sections.items():
        if len(section_data["nodes"]) >= 2:
            operations.append({
                "type": "addNode",
                "node": create_section_sticky(section_name, section_data, layout)
            })

    # 7. Move nodes to organized positions
    for section_name, section_data in sections.items():
        for i, node in enumerate(section_data["nodes"]):
            operations.append({
                "type": "moveNode",
                "nodeName": node["name"],
                "position": calculate_node_position(section_name, i, layout)
            })

    # 8. Apply all operations
    return n8n_update_partial_workflow(
        id=workflow_id,
        operations=operations,
        intent="Add visual organization for client presentation"
    )
```

### Node Classification

```python
def classify_nodes(nodes: list) -> dict:
    """Classify nodes into logical sections."""
    sections = {
        "input": {"nodes": [], "color": 2},
        "processing": {"nodes": [], "color": 3},
        "api": {"nodes": [], "color": 4},
        "branching": {"nodes": [], "color": 5},
        "notification": {"nodes": [], "color": 2},
        "output": {"nodes": [], "color": 3}
    }

    for node in nodes:
        # Skip sticky notes
        if node["type"] == "n8n-nodes-base.stickyNote":
            continue

        node_type = node["type"].lower()

        if "trigger" in node_type or "webhook" in node_type:
            sections["input"]["nodes"].append(node)
        elif "if" in node_type or "switch" in node_type or "merge" in node_type:
            sections["branching"]["nodes"].append(node)
        elif "httprequest" in node_type:
            sections["api"]["nodes"].append(node)
        elif "slack" in node_type or "email" in node_type or "discord" in node_type:
            sections["notification"]["nodes"].append(node)
        elif "code" in node_type or "set" in node_type or "function" in node_type:
            # Classify by position - early = processing, late = output
            if is_final_section(node, nodes):
                sections["output"]["nodes"].append(node)
            else:
                sections["processing"]["nodes"].append(node)
        else:
            sections["processing"]["nodes"].append(node)

    return sections
```

### Layout Calculation

```python
def calculate_section_layout(sections: dict) -> dict:
    """Calculate x/y positions for each section."""

    # Constants
    SECTION_GAP = 300      # Gap between sections
    NODE_GAP_X = 220       # Gap between nodes horizontally
    NODE_GAP_Y = 150       # Gap between nodes vertically
    STICKY_PADDING = 50    # Padding around sticky note

    layout = {}
    current_x = 100

    # Order sections left to right
    section_order = ["input", "processing", "api", "branching", "notification", "output"]

    for section_name in section_order:
        section = sections.get(section_name, {"nodes": []})
        if not section["nodes"]:
            continue

        node_count = len(section["nodes"])

        layout[section_name] = {
            "x": current_x,
            "y": 200,  # Base Y
            "width": max(400, node_count * NODE_GAP_X + STICKY_PADDING * 2),
            "height": 300,
            "node_positions": []
        }

        # Calculate node positions within section
        for i in range(node_count):
            layout[section_name]["node_positions"].append({
                "x": current_x + STICKY_PADDING + (i * NODE_GAP_X),
                "y": 300  # Nodes below sticky header
            })

        current_x += layout[section_name]["width"] + SECTION_GAP

    return layout
```

---

## MCP Operations Used

| Operation | Purpose |
|-----------|---------|
| `n8n_get_workflow` | Read current workflow structure |
| `n8n_update_partial_workflow` | Add sticky notes, move nodes |
| `addNode` operation | Create sticky notes |
| `moveNode` operation | Reposition nodes into sections |
| `removeNode` operation | Clean existing sticky notes |

---

## Example Output

Before:
```
[Webhook] ─→ [Code] ─→ [IF] ─→ [HTTP] ─→ [Slack] ─→ [Code]
                         ↓
                      [HTTP] ─→ [Code]
```

After:
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ## WF-09: Archive to Google Drive                                            │
│ Purpose: Create Google Drive folder structure and deliverables spreadsheet  │
└─────────────────────────────────────────────────────────────────────────────┘

┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│ 📥 Input      │ │ ⚙️ Processing │ │ 🌐 API Calls  │ │ 📤 Output     │
│               │ │               │ │               │ │               │
│ [Trigger]     │ │ [Prepare]     │ │ [Search]      │ │ [Return]      │
│               │ │ [Set IDs]     │ │ [Create]      │ │               │
│               │ │               │ │ [Move]        │ │               │
└───────────────┘ └───────────────┘ └───────────────┘ └───────────────┘
```

---

## Checklist

Before beautifying:
- [ ] Workflow exists and is accessible
- [ ] Backup workflow state (n8n versions or git snapshot)
- [ ] Identify workflow purpose for overview

After beautifying:
- [ ] All nodes visible and organized
- [ ] Section sticky notes describe purpose
- [ ] Overview sticky at top
- [ ] No nodes left unorganized
- [ ] Visual flow reads left-to-right

---

## Related

- **Principles**: N21 (Folders + Tags), N22 (State Checkpointing)
- **Skill**: [n8n-workflow-development](../skills/n8n-workflow-development/)
- **MCP Tool**: `n8n_update_partial_workflow`

---

## Color Reference

| Color Code | Visual | Recommended Use |
|------------|--------|-----------------|
| 1 | Yellow | Overview, highlights |
| 2 | Green | Input, notifications |
| 3 | Blue | Processing, output |
| 4 | Purple | External API |
| 5 | Gray | Branching, routing |
