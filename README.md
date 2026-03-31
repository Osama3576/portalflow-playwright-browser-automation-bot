# PortalFlow Playwright Browser Automation Bot

PortalFlow is a Python browser automation project built with Playwright. It logs into a portal, reads task rows from CSV, submits forms one by one, downloads result receipts for successful submissions, saves screenshots for failed rows, and generates a final Excel and CSV report.

## What this project demonstrates

- Browser automation with Playwright
- Login-based workflow automation
- Form submission using input rows from CSV
- Download handling
- Error screenshots
- Processing summary and Excel reporting
- A local demo portal for safe portfolio testing

## Features

- Starts a local demo portal automatically for testing
- Logs into the portal using provided credentials
- Reads task rows from CSV input
- Submits requests one by one
- Downloads a receipt file for successful submissions
- Captures screenshots for failed rows
- Exports results to CSV, Excel, and JSON
- Creates pipeline logs

## Project structure

```text
portalflow_playwright_browser_automation_bot/
├── app/
│   ├── automation.py
│   ├── demo_portal.py
│   ├── reporting.py
│   └── utils.py
├── data/
│   ├── inputs/
│   │   └── demo_tasks.csv
│   └── outputs/
├── input/
├── logs/
├── main.py
├── requirements.txt
└── run_demo.bat
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Install a Playwright browser:

```bash
python -m playwright install chromium
```

## Run the demo workflow

```bash
python main.py --use-demo-portal --input-file data/inputs/demo_tasks.csv --output-prefix portalflow_demo
```

Or on Windows:

```bash
run_demo.bat
```

## Custom input

Place your own CSV file in the `input/` folder and run:

```bash
python main.py --use-demo-portal --input-file input/custom_tasks.csv --output-prefix portalflow_custom
```

Required columns:

- `request_id`
- `applicant_name`
- `amount`
- `category`
- `notes`

## Demo credentials

- Username: `demo_admin`
- Password: `portal123`

## Output files

The workflow generates:

- `*_results.csv`
- `*_successful_rows.csv`
- `*_failed_rows.csv`
- `*.xlsx`
- `*_summary.json`
- downloaded receipts
- error screenshots
- `logs/pipeline.log`


