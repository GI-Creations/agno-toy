"""
PRD to PR Workflow: Automated Product Development Pipeline
===========================================================

Flow:
1. Generate PRD in Notion (using Claude)
2. Parse PRD → Create Linear issues (one per feature/task)
3. Linear issues → Create GitHub issues
4. Generate code implementation → Create PRs

This demonstrates a complete product development automation pipeline.
"""

import asyncio
import os
from typing import AsyncIterator

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.anthropic import Claude
from agno.tools.github import GithubTools
from agno.tools.linear import LinearTools
from agno.workflow import (
    Step,
    StepInput,
    StepOutput,
    Workflow,
)
from notion_tools import NotionTools
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


# =============================================================================
# STEP 1: PRD Generator Agent
# =============================================================================

prd_generator = Agent(
    name="PRD Generator",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[NotionTools()],
    instructions="""
    You are a Senior Product Manager who creates comprehensive PRDs.

    When given a product idea or feature request, create a detailed PRD in Notion with:

    **Title:** [Feature Name] - PRD

    **Sections:**
    1. **Executive Summary** (2-3 sentences)
    2. **Problem Statement** (What problem are we solving?)
    3. **Goals & Success Metrics** (Measurable outcomes)
    4. **User Stories** (As a [user], I want [goal], so that [benefit])
    5. **Functional Requirements** (Detailed features, numbered)
    6. **Technical Requirements** (Architecture, APIs, dependencies)
    7. **Non-Functional Requirements** (Performance, security, scalability)
    8. **Implementation Plan** (Phases/milestones)
    9. **Risks & Mitigations**
    10. **Open Questions**

    **For each Functional Requirement, format as:**
    FR-[number]: [Title]
    - Description: [detailed description]
    - Acceptance Criteria: [list of criteria]
    - Priority: High/Medium/Low
    - Effort: Small/Medium/Large

    Use the create_page tool to create this PRD in Notion.
    Return the PRD content in structured format for next steps.
    """,
    markdown=True,
)


# =============================================================================
# STEP 2: Linear Issue Generator
# =============================================================================

linear_issue_creator = Agent(
    name="Linear Issue Creator",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[LinearTools()],
    instructions="""
    You are a Technical Lead who breaks down PRDs into actionable Linear issues.

    Review the PRD from the previous step and:

    1. **Extract each Functional Requirement (FR-X)**
    2. **For each FR, create a Linear issue with:**
       - Title: "[Feature Name] - FR-X: [Requirement Title]"
       - Description: Include acceptance criteria and technical details
       - Priority: Map High→Urgent, Medium→High, Low→Medium
       - Labels: Add appropriate labels (frontend, backend, api, etc.)

    3. **Create additional issues for:**
       - Technical setup/infrastructure
       - Testing requirements
       - Documentation

    4. **Link related issues** by mentioning dependencies

    Return a structured summary:
    - Total issues created
    - Issue IDs and titles
    - Priority breakdown
    - Dependencies map
    """,
    markdown=True,
)


# =============================================================================
# STEP 3: GitHub Issue & PR Creator
# =============================================================================

github_token = os.getenv("GITHUB_TOKEN")

github_implementer = Agent(
    name="GitHub Implementation Agent",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[GithubTools(access_token=github_token)],
    instructions="""
    You are a Senior Engineer who creates GitHub issues and implementation plans.

    Review Linear issues from previous step and:

    **For each Linear issue:**

    1. **Create GitHub Issue:**
       - Title: Same as Linear issue
       - Body: Include:
         - Linear issue link
         - Acceptance criteria
         - Technical approach
         - Files to modify/create
         - Testing checklist
       - Labels: bug/enhancement/documentation
       - Assign to appropriate milestone

    2. **Generate Implementation Plan:**
       - List files to create/modify
       - Code structure outline
       - API endpoints (if applicable)
       - Database changes (if applicable)
       - Testing approach

    3. **Create a branch name suggestion:**
       - Format: feature/FR-X-short-description

    **Important:** For now, create GitHub issues with detailed implementation plans.
    In a real workflow, this would trigger actual code generation and PR creation.

    Return summary of:
    - GitHub issues created (with URLs)
    - Implementation plans generated
    - Recommended branch names
    - Next steps for development
    """,
    markdown=True,
)


# =============================================================================
# STEP 4: Documentation & Summary
# =============================================================================

workflow_documenter = Agent(
    name="Workflow Documenter",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[NotionTools()],
    instructions="""
    Create a comprehensive workflow execution summary in Notion.

    **Title:** "PRD to PR Workflow - [Feature Name] - Execution Summary"

    **Include:**
    1. **Workflow Overview**
       - Feature being developed
       - Execution timestamp
       - Status: Completed

    2. **PRD Summary**
       - Link to PRD
       - Key requirements
       - Success metrics

    3. **Linear Issues Created**
       - Total count
       - List with links
       - Priority breakdown

    4. **GitHub Issues & Implementation Plans**
       - Issues created with links
       - Branch names
       - Implementation strategy

    5. **Next Steps for Team**
       - Development roadmap
       - Who should work on what
       - Timeline estimates

    6. **Quick Links**
       - PRD
       - Linear project
       - GitHub repository

    Make it actionable and easy to scan!
    """,
    markdown=True,
)


# =============================================================================
# Build the Workflow
# =============================================================================

async def run_prd_to_pr_workflow():
    """
    Execute the complete PRD to PR automation workflow.
    """

    workflow = Workflow(
        name="PRD to PR Automation",
        description="End-to-end product development: PRD → Linear → GitHub → PR",
        db=SqliteDb(db_file="tmp/prd_to_pr_workflow.db"),
        steps=[
            Step(
                name="Generate PRD in Notion",
                agent=prd_generator,
                description="Create comprehensive PRD document",
            ),
            Step(
                name="Create Linear Issues from PRD",
                agent=linear_issue_creator,
                description="Break down PRD into actionable Linear issues",
            ),
            Step(
                name="Create GitHub Issues & Implementation Plans",
                agent=github_implementer,
                description="Create GitHub issues with detailed implementation plans",
            ),
            Step(
                name="Document Workflow Execution",
                agent=workflow_documenter,
                description="Create execution summary in Notion",
            ),
        ],
        add_workflow_history_to_steps=True,
    )

    print("=" * 70)
    print("PRD TO PR WORKFLOW - AUTOMATED PRODUCT DEVELOPMENT PIPELINE")
    print("=" * 70)
    print("\nFlow:")
    print("  1. Generate PRD in Notion (Claude)")
    print("  2. Create Linear Issues (from PRD)")
    print("  3. Create GitHub Issues (from Linear)")
    print("  4. Document Execution Summary")
    print("=" * 70)
    print()

    # Get feature input from user
    feature_idea = input("Enter your feature idea (or press Enter for demo): ").strip()

    if not feature_idea:
        feature_idea = """
        Create a real-time collaborative document editor feature for our application.
        Users should be able to edit documents simultaneously and see each other's changes.
        Include presence indicators, cursor tracking, and conflict resolution.
        Target: Web application, supports 10+ simultaneous users per document.
        """
        print(f"\nUsing demo feature: Real-time Collaborative Document Editor")

    print(f"\nStarting workflow for: {feature_idea[:100]}...")
    print()

    # Run workflow
    result_content = ""
    async for event in workflow.arun(
        input=f"Create a complete PRD and implementation plan for this feature:\n\n{feature_idea}",
        session_id="prd-to-pr-workflow",
        stream=True,
        stream_events=True,
    ):
        if hasattr(event, 'content') and event.content:
            result_content = event.content

    print("\n" + "=" * 70)
    print("WORKFLOW COMPLETED!")
    print("=" * 70)

    # Save results
    if result_content:
        with open("prd_to_pr_workflow_result.txt", "w", encoding="utf-8") as f:
            f.write("=" * 80 + "\n")
            f.write("PRD TO PR WORKFLOW RESULT\n")
            f.write("=" * 80 + "\n\n")
            f.write(result_content)
            f.write("\n\n" + "=" * 80 + "\n")

        print("\nResults saved to: prd_to_pr_workflow_result.txt")
        print("\nCheck your tools:")
        print("  - Notion: PRD + Execution Summary")
        print("  - Linear: Feature issues created")
        print("  - GitHub: Implementation issues created")
    else:
        print("\nNo content returned from workflow")


# =============================================================================
# Alternative: Simplified Version with Direct Code Generation
# =============================================================================

async def run_simplified_prd_workflow():
    """
    Simplified version that goes straight from PRD to GitHub issues.
    """

    workflow = Workflow(
        name="Simplified PRD Workflow",
        description="PRD → GitHub (skip Linear for speed)",
        steps=[
            Step(
                name="Generate PRD",
                agent=prd_generator,
            ),
            Step(
                name="Create GitHub Issues",
                agent=github_implementer,
            ),
        ],
        add_workflow_history_to_steps=True,
    )

    print("Running simplified PRD workflow...")

    async for event in workflow.arun(
        input="Create PRD for a user authentication system with OAuth support",
        session_id="simple-prd-workflow",
        stream=True,
    ):
        pass

    print("Simplified workflow completed!")


# =============================================================================
# Main Execution
# =============================================================================

if __name__ == "__main__":
    print("\nPRD to PR Workflow Options:")
    print("1. Full workflow (PRD → Linear → GitHub → Documentation)")
    print("2. Simplified workflow (PRD → GitHub)")

    choice = input("\nSelect option (1 or 2, default=1): ").strip() or "1"

    if choice == "2":
        asyncio.run(run_simplified_prd_workflow())
    else:
        asyncio.run(run_prd_to_pr_workflow())
