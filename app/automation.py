from __future__ import annotations

import platform
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

import pandas as pd
from playwright.sync_api import Page, sync_playwright


class PortalAutomationError(Exception):
    """Raised when the browser automation workflow cannot proceed."""


# Slow-motion settings for recording/demo videos.
# Increase these values if you want the automation to appear slower.
TYPING_DELAY_MS = 60
SHORT_WAIT_MS = 400
MEDIUM_WAIT_MS = 1200
LONG_WAIT_MS = 1800


def load_tasks(input_file: Path) -> list[dict[str, Any]]:
    """Load task rows from a CSV file."""
    frame = pd.read_csv(input_file)
    required_columns = {'request_id', 'applicant_name', 'amount', 'category', 'notes'}
    missing = required_columns - set(frame.columns)
    if missing:
        raise PortalAutomationError(f'Missing required columns: {", ".join(sorted(missing))}')

    rows = frame.fillna('').to_dict(orient='records')
    cleaned_rows: list[dict[str, Any]] = []

    for row in rows:
        try:
            amount_value = float(row.get('amount', 0) or 0)
        except (TypeError, ValueError):
            amount_value = 0.0

        cleaned_rows.append(
            {
                'request_id': str(row.get('request_id', '')).strip(),
                'applicant_name': str(row.get('applicant_name', '')).strip(),
                'amount': amount_value,
                'category': str(row.get('category', 'Standard')).strip() or 'Standard',
                'notes': str(row.get('notes', '')).strip(),
            }
        )

    return cleaned_rows


def resolve_browser_executable() -> str | None:
    """Return a system Chromium path for Linux containers when available."""
    if platform.system().lower() == 'linux':
        linux_path = Path('/usr/bin/chromium')
        if linux_path.exists():
            return str(linux_path)
    return None


def file_url_to_path(file_url: str) -> Path:
    """Convert a file:// URL into a valid local Path on Windows and POSIX systems."""
    parsed = urlparse(file_url)
    local_path = url2pathname(unquote(parsed.path))

    if platform.system().lower() == 'windows':
        if local_path.startswith('/') and len(local_path) > 2 and local_path[2] == ':':
            local_path = local_path[1:]
        if parsed.netloc and parsed.netloc not in ('', 'localhost'):
            return Path(f'//{parsed.netloc}{local_path}')
    elif parsed.netloc and parsed.netloc not in ('', 'localhost'):
        return Path(f'/{parsed.netloc}{local_path}')

    return Path(local_path)


def pause(page: Page, milliseconds: int) -> None:
    """Pause the browser flow for smoother, more visible demo playback."""
    page.wait_for_timeout(milliseconds)


def fill_input_slowly(page: Page, selector: str, value: str) -> None:
    """Clear an input and type text slowly so each step is visible."""
    locator = page.locator(selector)
    locator.click()
    locator.fill('')
    pause(page, SHORT_WAIT_MS)
    locator.type(value, delay=TYPING_DELAY_MS)
    pause(page, SHORT_WAIT_MS)


def select_option_slowly(page: Page, selector: str, value: str) -> None:
    """Select an option slowly for demo visibility."""
    pause(page, SHORT_WAIT_MS)
    page.select_option(selector, value)
    pause(page, MEDIUM_WAIT_MS)


def click_slowly(page: Page, selector: str) -> None:
    """Click an element slowly for demo visibility."""
    pause(page, SHORT_WAIT_MS)
    page.click(selector)
    pause(page, MEDIUM_WAIT_MS)


def run_workflow(
    portal_url: str,
    username: str,
    password: str,
    tasks: list[dict[str, Any]],
    download_dir: Path,
    screenshot_dir: Path,
    logger,
    headless: bool = True,
    browser_executable_path: str | None = None,
) -> list[dict[str, Any]]:
    """Run the browser workflow against the given portal."""
    results: list[dict[str, Any]] = []

    with sync_playwright() as playwright:
        launch_kwargs: dict[str, Any] = {
            'headless': headless,
            'downloads_path': str(download_dir),
        }
        executable_path = browser_executable_path or resolve_browser_executable()
        if executable_path:
            launch_kwargs['executable_path'] = executable_path

        try:
            browser = playwright.chromium.launch(**launch_kwargs)
        except Exception as exc:  # noqa: BLE001
            raise PortalAutomationError(
                'Could not launch Chromium. Run `python -m playwright install chromium` and try again.'
            ) from exc

        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        page.set_default_timeout(30000)

        logger.info('Opening portal page: %s', portal_url)
        if portal_url.startswith('file://'):
            portal_path = file_url_to_path(portal_url)
            logger.info('Resolved demo portal path: %s', portal_path)
            page.set_content(portal_path.read_text(encoding='utf-8'), wait_until='domcontentloaded')
        else:
            page.goto(portal_url, wait_until='domcontentloaded')

        pause(page, LONG_WAIT_MS)

        # Slow login flow for recording/demo.
        fill_input_slowly(page, '#username', username)
        fill_input_slowly(page, '#password', password)
        click_slowly(page, '#loginButton')
        page.locator('#dashboardSection').wait_for(state='visible')
        pause(page, LONG_WAIT_MS)
        logger.info('Login completed successfully.')

        for index, task in enumerate(tasks, start=1):
            logger.info('Processing row %s/%s: %s', index, len(tasks), task['request_id'])
            page.locator('#dashboardSection').wait_for(state='visible')
            pause(page, LONG_WAIT_MS)

            # Slow form filling so each step is visible in the video.
            fill_input_slowly(page, '#requestId', task['request_id'])
            fill_input_slowly(page, '#applicantName', task['applicant_name'])
            fill_input_slowly(page, '#amount', f"{task['amount']:.2f}")
            select_option_slowly(page, '#category', task['category'])
            fill_input_slowly(page, '#notes', task['notes'])

            click_slowly(page, '#submitButton')
            page.locator('#resultSection').wait_for(state='visible')
            pause(page, LONG_WAIT_MS)

            status_message = page.locator('#statusMessage').inner_text().strip()
            title = page.locator('#resultTitle').inner_text().strip()
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')

            result = {
                **task,
                'submitted_at': timestamp,
                'portal_title': title,
                'status_message': status_message,
                'status': 'FAILED',
                'download_path': None,
                'screenshot_path': None,
            }

            if 'Successful' in title:
                download_name = f"{task['request_id']}_receipt.csv"
                target_path = download_dir / download_name

                pause(page, MEDIUM_WAIT_MS)
                with page.expect_download() as download_info:
                    click_slowly(page, '#downloadReceipt')
                download = download_info.value
                download.save_as(str(target_path))
                result['status'] = 'SUCCESS'
                result['download_path'] = str(target_path)
                pause(page, LONG_WAIT_MS)
                logger.info('Downloaded receipt for %s', task['request_id'])
            else:
                screenshot_path = screenshot_dir / f"{task['request_id']}_error.png"
                page.screenshot(path=str(screenshot_path), full_page=True)
                result['screenshot_path'] = str(screenshot_path)
                pause(page, LONG_WAIT_MS)
                logger.info('Captured error screenshot for %s', task['request_id'])

            results.append(result)

            click_slowly(page, '#backToDashboard')
            page.locator('#dashboardSection').wait_for(state='visible')
            pause(page, LONG_WAIT_MS)

        context.close()
        browser.close()

    return results