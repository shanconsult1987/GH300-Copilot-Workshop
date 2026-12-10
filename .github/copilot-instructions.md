# Repository Instructions

## Project

Citizen Service Request Tracker.

This is a beginner-friendly Python application
for managing public sector citizen requests.

## Technology

- Python 3.10+
- JSON file storage
- Python standard library
- unittest for automated tests

## Restrictions

- Do not introduce Flask.
- Do not introduce FastAPI.
- Do not introduce a database.
- Do not introduce unnecessary dependencies.
- Keep the application simple.

## Coding Standards

- Use meaningful function names.
- Use snake_case.
- Use docstrings.
- Use clear variable names.
- Handle invalid inputs.
- Handle file operation errors.
- Avoid unnecessary duplication.

## Business Rules

Valid statuses:

- OPEN
- IN_PROGRESS
- CLOSED

Valid priorities:

- LOW
- MEDIUM
- HIGH

Citizen name, category and description
must not be empty.

## Testing

- Use unittest.
- Test positive and negative scenarios.
- Use temporary storage for tests.
- Do not modify actual application data
  during unit tests.

## Security

- Never hardcode credentials.
- Never expose sensitive citizen information.
- Validate user input.
- Review all generated code.
- Do not execute untrusted scripts.

## Copilot Instructions

Before significant changes:

1. Inspect the relevant files.
2. Explain the proposed changes.
3. Identify affected files.
4. Implement the changes.
5. Run the tests.
6. Explain the result.

Never claim that tests passed unless
they were actually executed.