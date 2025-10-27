"""
Custom Notion Tools using REST API
Provides direct integration with Notion without MCP server dependencies
"""

import os
import requests
from typing import Optional
from agno.tools import Toolkit


class NotionTools(Toolkit):
    """
    Custom toolkit for interacting with Notion via REST API.

    Features:
    - Create pages in Notion databases
    - Update existing pages
    - Search for pages in workspace
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        database_id: Optional[str] = None,
    ):
        super().__init__(name="notion_tools")

        self.api_key = api_key or os.getenv("NOTION_API_KEY")
        self.database_id = database_id or os.getenv("NOTION_DATABASE_ID")

        if not self.api_key:
            raise ValueError("NOTION_API_KEY is required")

        self.base_url = "https://api.notion.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json"
        }

        # Register tools
        self.register(self.create_page)
        self.register(self.update_page)
        self.register(self.search_pages)
        self.register(self.get_page)

    def create_page(self, title: str, content: str) -> str:
        """Create a new page in Notion database.

        Args:
            title: The title of the page
            content: The content/description to add to the page

        Returns:
            str: Success message with page URL or error message
        """
        try:
            if not self.database_id:
                return "Error: NOTION_DATABASE_ID not set. Please configure the database ID."

            data = {
                "parent": {"database_id": self.database_id},
                "properties": {
                    "Name": {
                        "title": [
                            {
                                "text": {
                                    "content": title
                                }
                            }
                        ]
                    }
                },
                "children": [
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [
                                {
                                    "type": "text",
                                    "text": {
                                        "content": content
                                    }
                                }
                            ]
                        }
                    }
                ]
            }

            response = requests.post(
                f"{self.base_url}/pages",
                headers=self.headers,
                json=data
            )
            response.raise_for_status()

            page_data = response.json()
            page_url = page_data.get("url", "")
            page_id = page_data.get("id", "")

            return f"Successfully created page: {title}\nPage ID: {page_id}\nURL: {page_url}"

        except requests.exceptions.HTTPError as e:
            error_msg = e.response.json() if e.response else str(e)
            return f"HTTP Error creating page: {error_msg}"
        except Exception as e:
            return f"Error creating page: {str(e)}"

    def update_page(self, page_id: str, content: str) -> str:
        """Update an existing Notion page by adding content.

        Args:
            page_id: The ID of the page to update (with or without hyphens)
            content: The content to append to the page

        Returns:
            str: Success message or error message
        """
        try:
            # Remove hyphens from page_id if present
            page_id = page_id.replace("-", "")

            data = {
                "children": [
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [
                                {
                                    "type": "text",
                                    "text": {
                                        "content": content
                                    }
                                }
                            ]
                        }
                    }
                ]
            }

            response = requests.patch(
                f"{self.base_url}/blocks/{page_id}/children",
                headers=self.headers,
                json=data
            )
            response.raise_for_status()

            return f"Successfully updated page {page_id} with new content"

        except requests.exceptions.HTTPError as e:
            error_msg = e.response.json() if e.response else str(e)
            return f"HTTP Error updating page: {error_msg}"
        except Exception as e:
            return f"Error updating page: {str(e)}"

    def search_pages(self, query: str, max_results: int = 5) -> str:
        """Search for pages in Notion workspace.

        Args:
            query: The search query
            max_results: Maximum number of results to return (default: 5)

        Returns:
            str: Search results with page titles and URLs
        """
        try:
            data = {
                "query": query,
                "filter": {
                    "property": "object",
                    "value": "page"
                },
                "page_size": max_results
            }

            response = requests.post(
                f"{self.base_url}/search",
                headers=self.headers,
                json=data
            )
            response.raise_for_status()

            results = response.json()
            pages = results.get("results", [])

            if not pages:
                return f"No pages found for query: {query}"

            output = f"Found {len(pages)} page(s) for '{query}':\n\n"
            for idx, page in enumerate(pages[:max_results], 1):
                title = "Untitled"
                if "properties" in page:
                    # Try different property names for title
                    for prop_name in ["Name", "Title", "title", "name"]:
                        if prop_name in page["properties"]:
                            title_data = page["properties"][prop_name].get("title", [])
                            if title_data:
                                title = title_data[0].get("text", {}).get("content", "Untitled")
                                break

                output += f"{idx}. {title}\n"
                output += f"   ID: {page.get('id', 'N/A')}\n"
                output += f"   URL: {page.get('url', 'N/A')}\n\n"

            return output

        except requests.exceptions.HTTPError as e:
            error_msg = e.response.json() if e.response else str(e)
            return f"HTTP Error searching pages: {error_msg}"
        except Exception as e:
            return f"Error searching pages: {str(e)}"

    def get_page(self, page_id: str) -> str:
        """Get details of a specific Notion page.

        Args:
            page_id: The ID of the page to retrieve

        Returns:
            str: Page details including title and properties
        """
        try:
            # Remove hyphens from page_id if present
            page_id = page_id.replace("-", "")

            response = requests.get(
                f"{self.base_url}/pages/{page_id}",
                headers=self.headers
            )
            response.raise_for_status()

            page_data = response.json()

            # Extract title
            title = "Untitled"
            if "properties" in page_data:
                for prop_name in ["Name", "Title", "title", "name"]:
                    if prop_name in page_data["properties"]:
                        title_data = page_data["properties"][prop_name].get("title", [])
                        if title_data:
                            title = title_data[0].get("text", {}).get("content", "Untitled")
                            break

            output = f"Page: {title}\n"
            output += f"ID: {page_data.get('id', 'N/A')}\n"
            output += f"URL: {page_data.get('url', 'N/A')}\n"
            output += f"Created: {page_data.get('created_time', 'N/A')}\n"
            output += f"Last edited: {page_data.get('last_edited_time', 'N/A')}\n"

            return output

        except requests.exceptions.HTTPError as e:
            error_msg = e.response.json() if e.response else str(e)
            return f"HTTP Error getting page: {error_msg}"
        except Exception as e:
            return f"Error getting page: {str(e)}"
