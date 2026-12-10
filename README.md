# Citizen Service Request Tracker

A beginner-friendly command-line application for recording and tracking citizen service requests. It uses only Python's standard library and stores requests in a local JSON file. It does not need a database, web server, or external packages.

## Requirements

- Python 3.10 or later

## Run the application

Open a terminal in the project folder and run:

```powershell
python app.py
```

The application displays a menu. Enter the number for the action you want:

1. **Create request** — enter a citizen name, category, description, and priority. The name, category, and description cannot be blank. Priority must be `LOW`, `MEDIUM`, or `HIGH`. New requests start with the `OPEN` status.
2. **View requests** — display all saved requests.
3. **Search request** — look up a request using its ID.
4. **Update status** — change a request to `OPEN`, `IN_PROGRESS`, or `CLOSED`.
5. **View summary** — show the total number of requests and counts for each status.
6. **Export requests to CSV** — write all requests to `citizen_requests.csv` in the current working directory. If there are no requests, the export contains the column headers and no data rows.
7. **Exit** — close the application.
8. **Request aging analysis** — calculate how many calendar days each request has been waiting and show its age-based priority. Requests without a valid creation date are reported as unavailable.

The application prints an error for invalid input or file errors and returns to the menu.

The CSV export includes the request ID, name, category, description, status, and priority.
New requests are stamped with their creation date. Aging analysis reports a suggested priority: `HIGH` after more than 7 days, `MEDIUM` after more than 3 days, and `LOW` otherwise. It does not overwrite the priority selected when the request was created.

## Data storage

Requests are stored in `requests.json` in the application's current working directory. The file is created when the first request is saved. Each request contains:

| Field | Description |
| --- | --- |
| `id` | Automatically generated request identifier |
| `name` | Citizen's name |
| `category` | Service category |
| `description` | Details of the request |
| `status` | `OPEN`, `IN_PROGRESS`, or `CLOSED` |
| `priority` | `LOW`, `MEDIUM`, or `HIGH` |
| `creation_date` | Date the request was created, used for aging analysis |

Keep a backup of `requests.json` if you need to preserve the records. The file contains citizen information; store and share it appropriately.

## How the code is organized

The application is implemented in `app.py`. Functions load and save JSON data, create and find requests, update statuses, and calculate the summary. The `main()` function provides the interactive menu and calls those functions.

Priority is selected by the user when creating a request. Aging analysis separately calculates a recommendation from the request's age; it does not change the stored priority.

## Tests and coverage

Run the automated tests from the project folder:

```powershell
python -m unittest discover -s tests -v
```

Tests use temporary storage rather than actual application data.

### Measured coverage

The latest measurement on December 10, 2026 ran 38 tests with no failures or errors and 6 expected failures documenting known application gaps.

| File | Executable lines | Covered lines | Uncovered lines | Line coverage |
| --- | ---: | ---: | ---: | ---: |
| `app.py` | 178 | 161 | 17 | 90.45% |

Uncovered executable lines: `150, 240, 271, 278, 282, 285, 286, 289, 290, 292, 294, 297, 301, 310, 311, 314, 321`.

These gaps cover counting `IN_PROGRESS` requests, writing CSV data rows, several interactive menu actions, and the script entry point. This measures line coverage, not branch coverage; execution within expected-failure tests also contributes to coverage. Results are a snapshot and may change as code and tests evolve.

### Generate a coverage report

Coverage.py is an optional development tool, not an application dependency. If it is not installed:

```powershell
python -m pip install coverage
```

Run the tests with coverage collection, then display missing lines:

```powershell
python -m coverage run --source=app -m unittest discover -s tests -v
python -m coverage report -m
```

Generate and open an HTML report with line-by-line highlighting in PowerShell:

```powershell
python -m coverage html -d "$env:TEMP\citizen-tracker-htmlcov"
Invoke-Item "$env:TEMP\citizen-tracker-htmlcov\index.html"
```