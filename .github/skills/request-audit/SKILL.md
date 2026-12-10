---
name: request-audit
description: Perform a complete business rule, quality and security audit of the Citizen Service Tracker. Use when reviewing request creation, status changes, JSON storage or application correctness.
---

# Request Audit Skill

## Objective

Perform a structured review of the Citizen Service
Request Tracker.

## Workflow

1. Inspect app.py.
2. Inspect tests/test_app.py.
3. Identify all application functions.
4. Identify all business rules.
5. Review input validation.
6. Review JSON persistence.
7. Review status updates.
8. Review summary calculations.
9. Identify missing test cases.
10. Prepare findings.

## Business Rules

Valid statuses:

- OPEN
- IN_PROGRESS
- CLOSED

Valid priorities:

- LOW
- MEDIUM
- HIGH

Required fields:

- Citizen name
- Category
- Description

## Security Checklist

- Validate user inputs.
- Handle file errors.
- Do not expose sensitive information.
- Avoid hardcoded credentials.
- Review external dependencies.
- Inspect MCP tool permissions.

## Output

Provide:

1. Executive summary.
2. Confirmed findings.
3. Potential risks.
4. Severity.
5. Evidence.
6. Recommended fixes.
7. Suggested test cases.

## Restrictions

- Do not modify files unless explicitly asked.
- Do not invent findings.
- Do not claim tests passed unless executed.
- Do not expose sensitive citizen data.