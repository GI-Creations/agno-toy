"""
PRD to PR Workflow with Code Generation
========================================

Enhanced workflow that includes actual code generation:
1. Generate PRD in Notion
2. Create Linear issues
3. Generate code implementation (AI-powered, Cursor-style)
4. Create GitHub issues
5. Create PRs with generated code

This simulates what Cursor IDE does but in an automated workflow.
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
# Enhanced Agents with Code Generation
# =============================================================================

prd_generator = Agent(
    name="PRD Generator",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[NotionTools()],
    instructions="""
    Create a comprehensive PRD in Notion.

    Focus on technical clarity:
    - Clear functional requirements
    - Detailed acceptance criteria
    - Technical architecture
    - API specifications
    - Data models

    Format requirements so they can be directly implemented.
    """,
    markdown=True,
)


linear_issue_creator = Agent(
    name="Linear Issue Creator",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[LinearTools()],
    instructions="""
    Create Linear issues from PRD with technical details.

    For each issue:
    - Clear title with FR reference
    - Technical implementation details
    - Code files to create/modify
    - API endpoints needed
    - Database schema changes
    - Testing requirements

    Make issues developer-ready.
    """,
    markdown=True,
)


code_generator = Agent(
    name="AI Code Generator (Cursor-style)",
    model=Claude(id="claude-sonnet-4-5"),
    instructions="""
    You are an AI coding assistant like Cursor that generates production-ready code.

    Based on Linear issues, generate:

    1. **Code Implementation:**
       - Complete, working code files
       - Follow best practices
       - Include error handling
       - Add comments and docstrings
       - Use type hints

    2. **File Structure:**
       ```
       src/
         ├── [feature]/
         │   ├── __init__.py
         │   ├── models.py
         │   ├── services.py
         │   ├── api.py
         │   └── tests.py
       ```

    3. **For Each File, Provide:**
       - File path
       - Complete code content
       - Dependencies needed
       - Environment variables

    4. **Testing Code:**
       - Unit tests
       - Integration tests
       - Test data fixtures

    5. **Documentation:**
       - README updates
       - API documentation
       - Setup instructions

    Format output as:
    ```
    FILE: path/to/file.py
    ```python
    [code content]
    ```

    DEPENDENCIES:
    - package1==1.0.0
    - package2>=2.0

    ENV VARS:
    - VARIABLE_NAME=description
    ```

    Generate complete, production-ready code!
    """,
    markdown=True,
)


github_token = os.getenv("GITHUB_TOKEN")

github_pr_creator = Agent(
    name="GitHub PR Creator",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[GithubTools(access_token=github_token)],
    instructions="""
    Create GitHub issues and prepare PR creation.

    For each Linear issue with generated code:

    1. **Create GitHub Issue:**
       - Link to Linear issue
       - Include implementation details
       - List files being added/modified
       - Add acceptance criteria checklist

    2. **Prepare PR Description:**
       ```markdown
       ## Description
       [What this PR does]

       ## Related Issues
       - Linear: [link]
       - GitHub: Closes #[issue_number]

       ## Changes
       - [ ] File 1: Description
       - [ ] File 2: Description

       ## Testing
       - [ ] Unit tests added
       - [ ] Integration tests added
       - [ ] Manual testing completed

       ## Checklist
       - [ ] Code follows style guide
       - [ ] Tests pass
       - [ ] Documentation updated
       ```

    3. **Branch Naming:**
       - feature/FR-X-descriptive-name

    **Note:** In production, this would actually create branches and PRs.
    For now, create detailed GitHub issues with implementation ready.
    """,
    markdown=True,
)


documentation_agent = Agent(
    name="Documentation Agent",
    model=Claude(id="claude-sonnet-4-5"),
    tools=[NotionTools()],
    instructions="""
    Create comprehensive workflow documentation.

    **Title:** "PRD to PR Execution - [Feature Name]"

    **Sections:**
    1. **Overview** - Feature summary
    2. **PRD** - Link and key requirements
    3. **Linear Issues** - Created issues with links
    4. **Code Generated** - Summary of files and changes
    5. **GitHub Issues** - Issues created with links
    6. **PRs Ready** - PR descriptions and branch names
    7. **Next Steps** - What developers need to do
    8. **Testing Plan** - How to verify implementation

    Make it actionable!
    """,
    markdown=True,
)


# =============================================================================
# Custom Executor for Code Generation Step
# =============================================================================

async def generate_and_save_code(
    step_input: StepInput,
) -> AsyncIterator[StepOutput]:
    """
    Generate code and save to files (simulation).
    In production, this would create actual files and git commits.
    """
    linear_issues = step_input.previous_step_content

    prompt = f"""
    Based on these Linear issues, generate complete code implementation:

    {linear_issues}

    Generate production-ready code for each issue including:
    - Python source files
    - Tests
    - Documentation
    - Dependencies

    Make it ready to commit!
    """

    try:
        response_iterator = code_generator.arun(
            prompt,
            stream=True,
            stream_events=True,
        )

        async for event in response_iterator:
            yield event

        response = code_generator.get_last_run_output()

        # In production, save generated code to files here
        # For now, return structured output
        yield StepOutput(
            content=f"Code Generated:\n\n{response.content}",
            metadata={
                "step": "code_generation",
                "files_generated": True,
            },
        )

    except Exception as e:
        yield StepOutput(
            content=f"Code generation failed: {str(e)}",
            success=False,
        )


# =============================================================================
# Build Enhanced Workflow
# =============================================================================

async def run_full_prd_to_pr_workflow():
    """
    Complete workflow with code generation.
    """

    workflow = Workflow(
        name="PRD to PR with Code Generation",
        description="Full automation: PRD → Linear → Code → GitHub → PR",
        db=SqliteDb(db_file="tmp/prd_to_pr_with_code.db"),
        steps=[
            Step(
                name="1. Generate PRD",
                agent=prd_generator,
                description="Create comprehensive PRD in Notion",
            ),
            Step(
                name="2. Create Linear Issues",
                agent=linear_issue_creator,
                description="Break down into developer tasks",
            ),
            Step(
                name="3. Generate Code (Cursor-style)",
                executor=generate_and_save_code,
                description="AI-powered code generation",
            ),
            Step(
                name="4. Create GitHub Issues & PRs",
                agent=github_pr_creator,
                description="Prepare PRs with generated code",
            ),
            Step(
                name="5. Document Everything",
                agent=documentation_agent,
                description="Create execution summary",
            ),
        ],
        add_workflow_history_to_steps=True,
    )

    print("=" * 80)
    print("PRD TO PR WORKFLOW WITH AI CODE GENERATION")
    print("=" * 80)
    print("\nThis workflow:")
    print("  ✓ Generates PRD in Notion")
    print("  ✓ Creates Linear issues")
    print("  ✓ Generates code implementation (AI-powered)")
    print("  ✓ Creates GitHub issues")
    print("  ✓ Prepares PRs with code")
    print("  ✓ Documents everything")
    print("=" * 80)
    print()

    # Feature input
    feature = input("Enter feature to build (or press Enter for demo): ").strip()

    if not feature:
        feature = "User Authentication System with OAuth2, email/password login, and JWT tokens"
        print(f"\nDemo Feature: {feature}")

    print(f"\nBuilding: {feature}")
    print("This will take a few minutes...\n")

    # Run workflow
    result_content = ""
    async for event in workflow.arun(
        input=f"Build this feature end-to-end:\n\n{feature}\n\nGenerate complete implementation with code, tests, and documentation.",
        session_id="prd-to-pr-code-gen",
        stream=True,
        stream_events=True,
    ):
        if hasattr(event, 'content') and event.content:
            result_content = event.content

    print("\n" + "=" * 80)
    print("WORKFLOW COMPLETED!")
    print("=" * 80)

    # Save results
    if result_content:
        with open("prd_to_pr_with_code_result.txt", "w", encoding="utf-8") as f:
            f.write("=" * 80 + "\n")
            f.write("PRD TO PR WITH CODE GENERATION - RESULT\n")
            f.write("=" * 80 + "\n\n")
            f.write(result_content)
            f.write("\n\n" + "=" * 80 + "\n")

        print("\n✓ Results saved to: prd_to_pr_with_code_result.txt")
        print("\n✓ Check your tools:")
        print("  - Notion: PRD + Documentation")
        print("  - Linear: Issues created")
        print("  - GitHub: Issues + PR descriptions")
        print("  - Code: Generated implementation (in result file)")
        print("\n✓ Next: Review generated code and create actual PRs!")


# =============================================================================
# Quick Test Workflow
# =============================================================================

async def quick_test():
    """
    Quick test with simple feature.
    """
    workflow = Workflow(
        name="Quick PRD Test",
        steps=[
            Step(name="Generate PRD", agent=prd_generator),
            Step(name="Create Linear Issues", agent=linear_issue_creator),
        ],
        add_workflow_history_to_steps=True,
    )

    print("Running quick test...")

    async for event in workflow.arun(
        input="Create PRD for a simple todo list feature",
        session_id="quick-test",
        stream=True,
    ):
        pass

    print("Quick test completed! Check Notion and Linear.")


if __name__ == "__main__":
    print("\nPRD to PR Workflow Options:")
    print("1. Full workflow with code generation")
    print("2. Quick test (PRD + Linear only)")

    choice = input("\nSelect (1 or 2, default=1): ").strip() or "1"

    if choice == "2":
        asyncio.run(quick_test())
    else:
        asyncio.run(run_full_prd_to_pr_workflow())
