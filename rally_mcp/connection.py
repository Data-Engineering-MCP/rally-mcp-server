import base64
import logging
import os
from typing import Any

import requests
from dotenv import load_dotenv

from rally_mcp.tools.GetWorkItem import GetWorkItem

logger = logging.getLogger(__name__)

load_dotenv()


class RallyConnection(GetWorkItem):
    """
    Manages authenticated communication with the Rally REST API v2.0.

    Authentication uses HTTP Basic Auth (username + password) encoded as
    a Base64 Authorization header, exactly like the Jira MCP server's
    approach with email + API token.
    """

    WSAPI_VERSION = "v2.0"

    def __init__(self):
        self.base_url = os.getenv("RALLY_BASE_URL", "https://rally1.rallydev.com").rstrip("/")
        self.username = os.getenv("RALLY_USERNAME")
        self.password = os.getenv("RALLY_PASSWORD")

        if not self.username or not self.password:
            raise ValueError(
                "RALLY_USERNAME and RALLY_PASSWORD must be set in the environment."
            )

        self._session: requests.Session | None = None
        self.verify_connection()

    # ------------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------------

    def _get_auth_headers(self) -> dict[str, str]:
        """Return HTTP headers with Basic Auth credentials."""
        credentials = base64.b64encode(
            f"{self.username}:{self.password}".encode()
        ).decode()
        return {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    # ------------------------------------------------------------------
    # Session
    # ------------------------------------------------------------------

    def verify_connection(self) -> None:
        """Create a persistent requests session and verify credentials."""
        try:
            self._session = requests.Session()
            self._session.headers.update(self._get_auth_headers())
            logger.info("Rally session created for user: %s", self.username)
        except Exception as exc:
            logger.error("Failed to create Rally session: %s", exc)
            raise

    # ------------------------------------------------------------------
    # HTTP
    # ------------------------------------------------------------------

    def rally_request(
        self,
        method: str,
        artifact_type: str,
        *,
        object_id: str | None = None,
        params: dict | None = None,
        payload: dict | None = None,
    ) -> dict[str, Any]:
        """
        Execute a request against the Rally WSAPI.

        Args:
            method:        HTTP verb (GET, POST, PUT, DELETE).
            artifact_type: Rally artifact type, e.g. "hierarchicalrequirement".
            object_id:     Optional Rally ObjectID for single-object endpoints.
            params:        Query-string parameters (e.g. query, fetch, pagesize).
            payload:       JSON body for POST/PUT requests.

        Returns:
            Parsed JSON response as a dict.
        """
        url = f"{self.base_url}/slm/webservice/{self.WSAPI_VERSION}/{artifact_type}"
        if object_id:
            url = f"{url}/{object_id}"

        logger.debug("%s %s params=%s", method, url, params)

        try:
            response = self._session.request(
                method,
                url,
                params=params,
                json=payload,
            )
            response.raise_for_status()
        except requests.HTTPError as exc:
            logger.error("Rally HTTP error: %s", exc)
            raise

        if not response.content:
            return {}

        return response.json()

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def cleanup(self) -> None:
        """Close the HTTP session."""
        if self._session:
            try:
                self._session.close()
                logger.info("Rally session closed.")
            except Exception as exc:
                logger.warning("Error closing Rally session: %s", exc)
