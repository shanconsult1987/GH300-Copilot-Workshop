import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP


mcp = FastMCP("Citizens Service Tracker")

DATA_FILE = (
    Path(__file__).resolve().parent.parent
    / "requests.json"
)


def read_requests():
    """Read requests from the application JSON file."""

    if not DATA_FILE.exists():
        return []

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError("Request data must be a list.")

        return data

    except json.JSONDecodeError as error:
        raise ValueError(
            "The request data file is corrupted."
        ) from error


@mcp.tool()
def get_all_requests():
    """
    Return all citizen service requests.

    This is a read-only operation.
    """

    requests = read_requests()

    return json.dumps(
        requests,
        indent=2
    )


@mcp.tool()
def get_request_by_id(request_id: str):
    """
    Find a citizen service request by its ID.

    Args:
        request_id: Unique citizen request ID.
    """

    if not request_id.strip():
        return "Request ID is required."

    requests = read_requests()

    for request in requests:

        if request.get("id") == request_id.strip().upper():

            return json.dumps(
                request,
                indent=2
            )

    return "Request not found."


@mcp.tool()
def get_request_summary():
    """
    Return the total number of requests
    and their status distribution.
    """

    requests = read_requests()

    summary = {
        "total": len(requests),
        "open": 0,
        "in_progress": 0,
        "closed": 0
    }

    for request in requests:

        status = request.get("status")

        if status == "OPEN":
            summary["open"] += 1

        elif status == "IN_PROGRESS":
            summary["in_progress"] += 1

        elif status == "CLOSED":
            summary["closed"] += 1

    return json.dumps(
        summary,
        indent=2
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")