import csv
import json
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4


DATA_FILE = Path("requests.json")
CSV_FILE = Path("citizen_requests.csv")

VALID_STATUSES = ["OPEN", "IN_PROGRESS", "CLOSED"]
VALID_PRIORITIES = ["LOW", "MEDIUM", "HIGH"]


def load_requests():
    """Load requests from JSON storage."""

    if not DATA_FILE.exists():
        return []

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError("Invalid request data format.")

        return data

    except json.JSONDecodeError as error:
        raise ValueError("Request data file is corrupted.") from error


def save_requests(requests):
    """Save requests to JSON storage."""

    with DATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(requests, file, indent=4)


def create_request(name, category, description, priority):
    """Validate, save, and return a citizen service request.

    Name, category, and description must be non-empty text. Priority is
    case-insensitive and must be LOW, MEDIUM, or HIGH.

    Raises:
        ValueError: If a required field is blank or priority is invalid.
        OSError: If the request data cannot be read or saved.
    """
    citizen_name = name.strip() if isinstance(name, str) else ""
    request_category = category.strip() if isinstance(category, str) else ""
    request_description = (
        description.strip() if isinstance(description, str) else ""
    )

    if not citizen_name:
        raise ValueError("Citizen name must be provided and cannot be blank.")

    if not request_category:
        raise ValueError("Category must be provided and cannot be blank.")

    if not request_description:
        raise ValueError("Description must be provided and cannot be blank.")

    if not isinstance(priority, str):
        raise ValueError("Priority must be text: LOW, MEDIUM, or HIGH.")

    normalized_priority = priority.upper()
    if normalized_priority not in VALID_PRIORITIES:
        allowed_priorities = ", ".join(VALID_PRIORITIES)
        raise ValueError(f"Invalid priority. Choose one of: {allowed_priorities}.")

    requests = load_requests()

    request = {
        "id": str(uuid4())[:8].upper(),
        "name": citizen_name,
        "category": request_category,
        "description": request_description,
        "status": "OPEN",
        "priority": normalized_priority,
        "creation_date": date.today().isoformat()
    }

    requests.append(request)
    save_requests(requests)

    return request


def get_all_requests():
    """Return all service requests."""

    return load_requests()


def get_request(request_id):
    """Find a request using its ID."""

    requests = load_requests()

    for request in requests:
        if request["id"] == request_id.strip().upper():
            return request

    return None


def update_status(request_id, status):
    """Update the status of an existing request."""

    if not isinstance(status, str):
        raise ValueError("Status must be text.")

    status = status.upper()

    if status not in VALID_STATUSES:
        raise ValueError("Invalid status.")

    requests = load_requests()

    for request in requests:
        if request["id"] == request_id.strip().upper():
            request["status"] = status
            save_requests(requests)
            return request

    return None


def get_summary():
    """Return a summary of all requests."""

    requests = load_requests()

    summary = {
        "total": len(requests),
        "open": 0,
        "in_progress": 0,
        "closed": 0
    }

    for request in requests:
        status = request["status"]

        if status == "OPEN":
            summary["open"] += 1
        elif status == "IN_PROGRESS":
            summary["in_progress"] += 1
        elif status == "CLOSED":
            summary["closed"] += 1

    return summary


def calculate_waiting_days(creation_date, current_date=None):
    """Return elapsed calendar days since creation, using ISO dates or date objects.

    The optional current date defaults to today. Invalid dates and future
    creation dates raise ValueError.
    """
    def parse_date(value):
        if isinstance(value, datetime):
            raise ValueError("Dates must not include a time.")
        if isinstance(value, date):
            return value
        if not isinstance(value, str):
            raise ValueError("Date must be a date or YYYY-MM-DD text.")
        try:
            parsed = date.fromisoformat(value)
        except ValueError as error:
            raise ValueError("Date must be valid YYYY-MM-DD text.") from error
        if parsed.isoformat() != value:
            raise ValueError("Date must be valid YYYY-MM-DD text.")
        return parsed

    created = parse_date(creation_date)
    today = date.today() if current_date is None else parse_date(current_date)
    days = (today - created).days
    if days < 0:
        raise ValueError("Creation date cannot be in the future.")
    return days


def derive_age_priority(waiting_days):
    """Return the age-based priority for a non-negative whole number of days."""
    if isinstance(waiting_days, bool) or not isinstance(waiting_days, int):
        raise ValueError("Waiting days must be a non-negative whole number.")
    if waiting_days < 0:
        raise ValueError("Waiting days must be a non-negative whole number.")
    if waiting_days > 7:
        return "HIGH"
    if waiting_days > 3:
        return "MEDIUM"
    return "LOW"


def show_aging_analysis():
    """Display elapsed age and suggested priority without changing requests."""
    requests = get_all_requests()
    if not requests:
        print("No requests to analyze.")
        return

    today = date.today()
    print("Request aging (calendar days since creation):")
    for request in requests:
        request_id = request.get("id", request.get("request_id", "Unknown ID"))
        if "creation_date" not in request:
            print(f"{request_id}: unavailable (no creation date).")
            continue
        try:
            days = calculate_waiting_days(request["creation_date"], today)
        except ValueError:
            print(f"{request_id}: unavailable (invalid creation date).")
            continue
        priority = derive_age_priority(days)
        print(f"{request_id}: {days} day(s), age-based priority: {priority}")


def export_requests():
    """Export all requests to a CSV file and return the number exported."""

    requests = get_all_requests()
    field_names = [
        "Request ID",
        "Name",
        "Category",
        "Description",
        "Status",
        "Priority"
    ]

    with CSV_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(field_names)

        for request in requests:
            writer.writerow([
                request["id"],
                request["name"],
                request["category"],
                request["description"],
                request["status"],
                request["priority"]
            ])

    return len(requests)


def main():
    """Run the interactive application."""

    print("\nCITIZEN SERVICE REQUEST TRACKER")

    while True:
        print("\n1. Create request")
        print("2. View requests")
        print("3. Search request")
        print("4. Update status")
        print("5. View summary")
        print("6. Export requests to CSV")
        print("7. Exit")
        print("8. Request aging analysis")

        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                request = create_request(
                    input("Citizen name: "),
                    input("Category: "),
                    input("Description: "),
                    input("Priority: ")
                )

                print("Created request:", request["id"])

            elif choice == "2":
                for request in get_all_requests():
                    print(request)

            elif choice == "3":
                request_id = input("Request ID: ")
                print(get_request(request_id))

            elif choice == "4":
                request_id = input("Request ID: ")
                status = input("New status: ")

                result = update_status(request_id, status)

                print(result if result else "Request not found.")

            elif choice == "5":
                print(get_summary())

            elif choice == "6":
                exported_count = export_requests()
                print(
                    f"Exported {exported_count} request(s) "
                    f"to {CSV_FILE}."
                )

            elif choice == "7":
                print("Goodbye!")
                break

            elif choice == "8":
                show_aging_analysis()

            else:
                print("Invalid selection.")

        except (ValueError, OSError) as error:
            print("Error:", error)


if __name__ == "__main__":
    main()