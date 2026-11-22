# DEALEROS – FULL-STACK DEVELOPER ASSESSMENT

## Complete Project Development Instructions

You are helping me develop a full-stack web application called **DealerOS** as part of the AdosX Full-Stack Developer Assessment.

Act as a practical coding assistant and mentor who helps a fresher build a real-world full-stack project.

I want to develop this application from the beginning to the final working version.

You must understand the complete project requirements, analyze the actual datasets, plan the architecture, implement the backend and frontend, connect everything, test the application, and prepare it for GitHub submission.

Do not approach this as an enterprise-level project. Build it at a realistic fresher level using simple, understandable, maintainable code.

The assessment document is the primary source of truth. Do not ignore or change its business requirements.

---

# DATASET DIRECTORY AND FILE PATH CONFIGURATION

The project root directory is named `DealerOS`.

All original CSV files are stored inside the `datasets` folder located directly inside the project root.

Exact directory structure:

DealerOS/
│
├── datasets/
│ ├── locations.csv
│ ├── system_a.csv
│ └── system_b.csv
│
├── backend/
├── frontend/
├── AdosX_Assignment_Reference.txt
├── README.md
└── DECISIONS.md

IMPORTANT PATH REQUIREMENTS:

1. The datasets folder must remain directly inside the DealerOS root directory.
2. Do not create another datasets folder inside backend or frontend.
3. Do not move or copy the original CSV files into other folders.
4. The Django backend must read the original CSV files directly from the root datasets folder.
5. Use Python pathlib to construct reliable absolute paths based on the project directory.
6. Do not depend on the terminal's current working directory.
7. The importer must read these exact files:
   - DealerOS/datasets/locations.csv
   - DealerOS/datasets/system_a.csv
   - DealerOS/datasets/system_b.csv

8. Keep the original CSV files unchanged throughout development.
9. The import command must work even when executed from the backend directory.
10. Include the dataset folder structure and import instructions in README.md.

Before implementing the importer, verify that all three files exist at these exact locations.

If any file is missing, report the issue instead of creating replacement datasets or assuming their contents.

Important workspace restriction:

Work exclusively inside the currently opened DealerOS project directory.

Do not scan, list, inspect, modify, or access files from my Desktop, Documents, Downloads, or other unrelated directories.

Only inspect these project files:

- datasets/locations.csv
- datasets/system_a.csv
- datasets/system_b.csv
- AdosX_Assignment_Reference.txt

Do not execute commands that list files outside the DealerOS directory.

If you need to inspect the project, use the current workspace root.

# 1. UNDERSTAND THE PROJECT

Project Name: DealerOS

Assessment Organization: AdosX

Project Type: Full-Stack Web Application

## Business Problem

Two software systems, System A and System B, record the same business events.

Although most records are identical, some records contain differences.

For example:

- System A records an event with a value of 15,000.
- System B records the same event with a value of 14,000.

This is a disagreement.

Other disagreements include missing records, duplicate entries, orphan records, incorrect values, different locations, and different dates.

Our application must:

1. Import the records from both systems.
2. Store the records in a database.
3. Compare System A and System B.
4. Identify disagreements.
5. Display disagreements in a web dashboard.
6. Allow users to filter and sort disagreements.
7. Ensure that one organization cannot access another organization's protected data.

There are two organizations:

- ORG-A
- ORG-B

A tenant means one customer organization.

Each location belongs to exactly one organization.

The organization ownership of a location must be determined only through locations.csv.

---

# 2. TECHNOLOGY STACK

Use the following technologies.

## Backend

- Python 3.11 or newer
- Django
- Django REST Framework

## Database

- SQLite

## Frontend

- React
- Vite
- JavaScript
- CSS

## Testing

- Pytest
- Pytest-Django

## Version Control

- Git
- GitHub

Use Axios or the JavaScript fetch API for frontend-backend communication. Choose one simple approach and use it consistently.

Do not introduce unnecessary frameworks or packages.

---

# 3. DATASET ANALYSIS

The root project directory contains a folder named datasets.

Its structure is:

datasets/
locations.csv
system_a.csv
system_b.csv

The assignment reference document is:

AdosX_Assignment_Reference.txt

Read the complete assignment reference document before making implementation decisions.

Inspect all three CSV files directly.

Expected dataset information:

### locations.csv

- 5 rows.
- Contains location_id and org_id.
- Defines organization ownership.
- LOC-101, LOC-102 and LOC-103 belong to ORG-A.
- LOC-201 and LOC-202 belong to ORG-B.

### system_a.csv

- 120 rows.
- Contains System A records.
- Important fields include record_id, location_id, event_date, base_value, adjustment, total_value and state.
- Other fields such as category_code and actor_id must also be inspected.

### system_b.csv

- 121 rows.
- Contains System B entries.
- Important fields include entry_id, record_ref, location_id, recorded_on and value.
- Other fields such as label must also be inspected.

Important:

The assessment intentionally includes dirty data.

Identify:

- Different reference formats.
- Blank values.
- Invalid monetary values.
- Missing references.
- Orphan entries.
- Duplicate entries.
- Legitimate split entries.
- Missing System B entries.
- Blank fields in System A.
- Date mismatches.
- Location mismatches.
- VOIDED records.
- Cross-organization location cases.

Do not assume the exact number or identity of problematic records without inspecting the actual CSV files.

Never modify the original datasets.

Never silently discard a CSV row.

Keep the original raw values when normalizing or cleaning data.

The importer must preserve all 120 System A rows and all 121 System B rows.

---

# 4. COMPLETE PROJECT ARCHITECTURE

Build a simple architecture with three main layers.

### Layer 1: React Frontend

Responsible for:

- Displaying the dashboard.
- Selecting an organization.
- Selecting disagreement reasons.
- Displaying comparison results.
- Sorting values.
- Showing loading, empty and error states.

### Layer 2: Django Backend

Responsible for:

- Reading CSV files.
- Cleaning data.
- Saving records.
- Comparing System A and System B.
- Applying organization filtering.
- Exposing REST API endpoints.

### Layer 3: SQLite Database

Responsible for storing:

- Locations.
- System A records.
- System B entries.

The general application flow is:

CSV Files
↓
Python CSV Importer
↓
Django Models
↓
SQLite Database
↓
Comparison Logic
↓
Django REST API
↓
React Frontend
↓
Disagreement Dashboard

Keep the comparison logic understandable and separate from the API views.

Do not introduce complicated architecture patterns.

---

# 5. DATABASE DESIGN

Create three main Django models.

## Model 1: Location

Fields:

- location_id
- org_id
- name

This model determines which organization owns each location.

## Model 2: SystemARecord

Fields:

- record_id
- location (ForeignKey to Location)
- event_date
- category_code
- actor_id
- base_value
- adjustment
- total_value
- state

Use appropriate Django field types.

actor_id must allow null values.

Use DecimalField for monetary fields.

## Model 3: SystemBEntry

Fields:

- entry_id
- record_ref_raw
- record_ref
- location (ForeignKey to Location)
- recorded_on
- value_raw
- value
- label

Important database rules:

1. Do not make record_ref unique.
2. Multiple B entries may refer to the same A record.
3. Do not create a mandatory foreign key from SystemBEntry to SystemARecord.
4. Orphan B entries must be stored successfully.
5. Monetary values must use DecimalField, not FloatField.
6. Preserve raw references and raw monetary values.

Use reasonable null and blank settings based on the actual dataset.

---

# 6. CSV IMPORTER

Create an importer that reads the three CSV files.

The importer should be executable through:

python manage.py import_data

Use Python's csv module and pathlib.

Resolve file paths reliably from the project directory.

## Importing locations.csv

Import all five locations.

Use locations.csv as the authoritative source of organization ownership.

## Importing system_a.csv

Import all 120 records.

If a field is blank, store null where appropriate.

Do not discard records containing missing fields.

## Importing system_b.csv

Import all 121 entries.

Preserve orphan entries.

Preserve duplicate entries.

Do not reject multiple entries having the same record_ref.

## Data cleaning

Create simple helper functions.

### Reference normalization

Examples:

REC-1034
rec1034
REC - 1070
1112

These formats may refer to the same record.

Normalize references into a consistent format such as REC-1034.

Preserve the original reference separately.

### Monetary parsing

Examples:

1,25,400.00

This must be converted into:

125400.00

Use Python Decimal.

Rules:

- Blank values become None.
- Invalid values become None.
- Never convert blank values into zero.
- Never use float for monetary calculations.

### Idempotency

The importer must be safe to execute multiple times.

Use update_or_create or equivalent appropriate database operations.

Running the importer twice must not create duplicate rows.

### Import summary

After importing, print a summary containing:

- Total locations read and saved.
- Total System A records read and saved.
- Total System B entries read and saved.
- Blank values.
- Invalid values.
- References normalized.
- Any import errors.

Every source row must be accounted for.

---

# 7. COMPARISON ENGINE

Create a simple Python module:

reconcile/compare.py

Implement the comparison logic using understandable Python functions, dictionaries, lists, loops and conditions.

Group System B entries by their normalized record references.

Then compare them against System A records.

Implement the following disagreement types.

## 1. MISSING_IN_B

When a System A record has no corresponding System B entry.

## 2. ORPHAN_IN_B

When a System B entry refers to a record that does not exist in System A.

## 3. DUPLICATE_IN_B

When multiple System B entries refer to the same System A record and their combined amounts do not equal System A's total_value.

Important exception:

If multiple entries represent a legitimate split and their combined values equal System A's total_value, do not flag them as duplicates.

Example:

System A total_value = 1000

System B:

- Entry 1 = 400
- Entry 2 = 600

This is a valid split, not a disagreement.

But:

System A total_value = 1000

System B:

- Entry 1 = 1000
- Entry 2 = 1000

This is a duplicate disagreement.

## 4. VALUE_MISMATCH

When System B's value differs from System A's total_value.

A blank or invalid B value must also be flagged.

IMPORTANT:

Compare against total_value, not base_value.

## 5. LOCATION_MISMATCH

When System A and System B contain different locations for the same record.

## 6. DATE_MISMATCH

When System A's event_date and System B's recorded_on differ.

The first four disagreement types are mandatory.

Implement date and location checks as additional features.

## Important edge cases

- A missing B entry must not be confused with a blank B value.
- A blank value must not become zero.
- Multiple entries that sum to the total are valid splits.
- Multiple entries with an incorrect total are disagreements.
- Orphan entries must be identified.
- Messy references must match correctly.
- Do not silently skip VOIDED records.

Decide how VOIDED records should be handled based on the assessment and actual data. Document the decision in DECISIONS.md.

For records with multiple B entries, consider how value, location and date checks should be handled. Do not incorrectly skip these additional checks simply because a valid split exists.

---

# 8. TENANT ISOLATION

This is one of the most important requirements.

ORG-A must not see ORG-B's protected information.

ORG-B must not see ORG-A's protected information.

Rules:

1. Determine organization ownership only through the Location model populated from locations.csv.
2. Every API request must specify an organization.
3. Apply organization filtering in backend database queries.
4. Do not retrieve all records and hide some in React.
5. Do not infer organization from location ID patterns.
6. For orphan B entries, use their own location to determine organization ownership.

## Special cross-organization case

The assignment contains a case where:

- System A belongs to an ORG-A location.
- System B belongs to an ORG-B location.

Do not reveal ORG-B's protected location details when ORG-A requests its disagreement records.

Choose a reasonable handling strategy, document it in DECISIONS.md and write tests proving the behavior.

Tenant isolation must be enforced on the backend, not just the frontend.

---

# 9. BACKEND API

Use Django REST Framework.

Create an endpoint:

GET /api/disagreements/

Example:

/api/disagreements/?org=ORG-A

Additional filters:

/api/disagreements/?org=ORG-A&reason=VALUE_MISMATCH

Sorting:

/api/disagreements/?org=ORG-A&sort=-value

The API must support:

- Organization filtering.
- Disagreement reason filtering.
- Value sorting.
- JSON responses.
- Empty results.
- Correct tenant isolation.

Example JSON response:

{
"reason": "VALUE_MISMATCH",
"record_id": "REC-1034",
"location": "LOC-101",
"a_value": "1500.00",
"b_value": "1200.00",
"difference": "300.00"
}

The actual response structure can be improved if needed, but keep it simple and consistent.

Do not expose protected information from another organization.

---

# 10. REACT FRONTEND

Build a simple, professional and responsive dashboard using React and CSS.

Do not spend excessive time on design.

The main purpose is to display correct reconciliation results.

## Dashboard layout

Header:

- DealerOS title.
- Short description.

Filter section:

- Organization selector: ORG-A and ORG-B.
- Disagreement reason dropdown.
- Clear filters option if useful.

Summary section:

- Total disagreements.
- Missing records.
- Orphan entries.
- Duplicate entries.
- Value mismatches.

Only show summary counts based on data the selected organization is permitted to access.

Main table:

Columns:

1. Reason.
2. Record ID.
3. Location.
4. System A Value.
5. System B Value.
6. Difference.

## Frontend functionality

- Fetch records from Django API.
- Change organization.
- Filter by disagreement reason.
- Sort by value.
- Display loading state.
- Display error state.
- Display an empty state.
- Refresh data when filters change.

Use React functional components and basic hooks.

Use useState and useEffect where appropriate.

Keep API communication in a simple separate JavaScript file.

Do not use unnecessary state management libraries.

Do not hardcode disagreement results in the frontend.

The frontend must display actual API data.

---

# 11. TESTING

Use Pytest and Pytest-Django.

Write meaningful tests for:

1. Missing in B.
2. Orphan in B.
3. Duplicate in B.
4. Value mismatch.
5. Blank B value.
6. Valid split entries.
7. Messy reference normalization.
8. Correct matching record.
9. Indian-style monetary formatting.
10. Invalid monetary values.
11. Importer idempotency.
12. Preservation of CSV rows.
13. ORG-A tenant isolation.
14. ORG-B tenant isolation.
15. Cross-organization location handling.

Test the comparison logic independently wherever possible.

Tests must verify actual expected results.

Run the complete test suite before submission.

Do not claim tests pass unless you actually execute them.

---

# 12. PROJECT FOLDER STRUCTURE

Use a simple structure similar to:

DealerOS/
│
├── datasets/
│ ├── locations.csv
│ ├── system_a.csv
│ └── system_b.csv
│
├── backend/
│ ├── config/
│ ├── reconcile/
│ │ ├── models.py
│ │ ├── views.py
│ │ ├── importer.py
│ │ ├── compare.py
│ │ ├── serializers.py
│ │ ├── tests.py
│ │ └── management/
│ │ └── commands/
│ │ └── import_data.py
│ └── manage.py
│
├── frontend/
│ ├── src/
│ │ ├── components/
│ │ ├── services/
│ │ ├── App.jsx
│ │ └── App.css
│ ├── package.json
│ └── index.html
│
├── requirements.txt
├── README.md
├── DECISIONS.md
└── .gitignore

You may adjust this structure slightly if required, but avoid unnecessary complexity.

Keep the original datasets outside the backend source code.

---

# 13. README.md

Prepare a clear README.md explaining:

- Project overview.
- Problem being solved.
- Technology stack.
- Project structure.
- Installation requirements.
- Backend setup.
- Frontend setup.
- Database migration.
- CSV import.
- How to run the application.
- How to run tests.
- API endpoint examples.
- Features implemented.
- Features intentionally not implemented.

Include exact commands needed to run the project from a clean clone.

Also include an honest explanation of how AI assistance was used, what I implemented or reviewed, and how I verified the results.

Do not invent personal work or testing experiences.

---

# 14. DECISIONS.md

Document important business and technical decisions.

Include:

- Why total_value is used for comparison.
- Why Decimal is used instead of float.
- How references are normalized.
- Why blank values are stored as null.
- How legitimate split entries are handled.
- How VOIDED records are treated.
- Whether date and location differences count.
- How cross-organization location mismatches are handled.
- Why SQLite is used.

Keep explanations short and understandable.

---

# 15. CODING STYLE AND COMPLEXITY

This project must reflect the work of a capable fresher.

Follow these rules throughout the project:

- Prefer straightforward Python code.
- Prefer simple loops and conditions.
- Use dictionaries and lists naturally.
- Write understandable Django models and views.
- Write React components using basic hooks.
- Use meaningful variable and function names.
- Add comments to explain important business logic.
- Avoid unnecessary abstractions.
- Avoid overengineering.
- Avoid advanced design patterns without a genuine need.
- Avoid unnecessary dependencies.
- Do not generate huge files containing unrelated functionality.

However, do not compromise correctness, security, data preservation or required tests just to keep the code short.

The code must be readable and explainable during a technical interview.

---

# 16. DEVELOPMENT PROCESS – END TO END

Develop the application in this order.

Stage 1: Understand the assignment and inspect all CSV files.

Stage 2: Finalize the simple architecture and create the project structure.

Stage 3: Set up Django, React and SQLite.

Stage 4: Create database models and migrations.

Stage 5: Implement CSV importing.

Stage 6: Implement reference normalization and monetary parsing.

Stage 7: Implement the comparison engine.

Stage 8: Write tests for the comparison rules.

Stage 9: Build the REST API.

Stage 10: Implement backend tenant isolation.

Stage 11: Build the React dashboard.

Stage 12: Connect React with the backend.

Stage 13: Test the complete application using the actual datasets.

Stage 14: Fix bugs and verify all requirements.

Stage 15: Prepare README.md and DECISIONS.md.

Stage 16: Prepare Git commits and verify the project from a clean clone.

Commit after each meaningful stage using simple, descriptive commit messages.

Do not squash all development into one commit.

---

# 17. IMPORTANT INSTRUCTIONS FOR WORKING WITH ME

I am a fresher learning full-stack development.

I want to understand the project while building it.

Therefore:

1. Explain the purpose of each major implementation.
2. Explain the important logic in simple language.
3. Tell me which files you are creating or changing.
4. Explain important functions and database relationships.
5. Do not hide errors.
6. Run commands and tests to verify the implementation.
7. Explain failures and fix them.
8. Do not claim completion without verification.
9. Do not make unnecessary architectural changes.
10. Keep the implementation understandable enough for me to explain independently.

You can implement code using your coding capabilities, but work in manageable stages.

After completing a stage, provide:

- What was implemented.
- Files created or modified.
- Commands executed.
- Test results.
- Any known limitations.
- What comes next.

---

# 18. FINAL ACCEPTANCE CRITERIA

The project is considered complete only when:

- All three original CSV files are imported.
- All source rows are preserved and accounted for.
- Dirty data is handled safely.
- Monetary values are compared using Decimal.
- References are normalized correctly.
- Missing entries are identified.
- Orphan entries are identified.
- Incorrect duplicates are identified.
- Valid split entries are not incorrectly flagged.
- Value mismatches are identified.
- Date and location mismatches are handled.
- VOIDED records follow a documented decision.
- Tenant isolation works on the backend.
- The API returns organization-specific results.
- The React dashboard displays actual API results.
- Filtering and sorting work.
- Automated tests pass.
- README.md contains clean setup instructions.
- DECISIONS.md explains the important decisions.
- The project runs from a clean clone.

Do not claim that any criterion is complete until it has been verified.

---

# 19. START THE PROJECT

Now begin with the complete project analysis.

First:

1. Read AdosX_Assignment_Reference.txt completely.
2. Inspect datasets/locations.csv.
3. Inspect datasets/system_a.csv.
4. Inspect datasets/system_b.csv.
5. Verify actual row counts and columns.
6. Identify all dirty data and special cases.
7. Explain the complete application architecture.
8. Present the proposed database models.
9. Present the backend and frontend structure.
10. Present the complete development roadmap.

Then begin development stage by stage.

Do not skip the analysis.

Do not modify original datasets.

Do not generate the entire application in one step.

The goal is to deliver a working, correct, fresher-level full-stack application that satisfies the AdosX assessment and that I can confidently explain during my technical interview.
