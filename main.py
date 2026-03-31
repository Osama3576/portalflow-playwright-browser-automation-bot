from __future__ import annotations

import argparse
from pathlib import Path

from app.automation import PortalAutomationError, load_tasks, run_workflow
from app.demo_portal import DemoPortalServer
from app.reporting import export_reports
from app.utils import ensure_directories, setup_logger, write_json


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'data'
OUTPUT_DIR = DATA_DIR / 'outputs'
DOWNLOAD_DIR = OUTPUT_DIR / 'downloads'
SCREENSHOT_DIR = OUTPUT_DIR / 'screenshots'
LOG_DIR = BASE_DIR / 'logs'



def build_parser() -> argparse.ArgumentParser:
    """Create and return the command-line parser."""
    parser = argparse.ArgumentParser(description='PortalFlow Playwright Browser Automation Bot')
    parser.add_argument('--use-demo-portal', action='store_true', help='Use the built-in local demo portal page.')
    parser.add_argument('--portal-url', type=str, default='', help='Portal URL when not using the demo portal.')
    parser.add_argument('--input-file', type=str, default='data/inputs/demo_tasks.csv', help='CSV file containing task rows.')
    parser.add_argument('--output-prefix', type=str, default='portalflow_run', help='Prefix for exported files.')
    parser.add_argument('--username', type=str, default='demo_admin', help='Portal username.')
    parser.add_argument('--password', type=str, default='portal123', help='Portal password.')
    parser.add_argument('--headed', action='store_true', help='Run the browser in headed mode.')
    return parser



def main() -> int:
    """Run the full PortalFlow automation pipeline."""
    parser = build_parser()
    args = parser.parse_args()

    ensure_directories([OUTPUT_DIR, DOWNLOAD_DIR, SCREENSHOT_DIR, LOG_DIR])
    logger = setup_logger(LOG_DIR / 'pipeline.log')

    input_path = BASE_DIR / args.input_file
    if not input_path.exists():
        parser.error(f'Input file not found: {input_path}')

    portal_helper = DemoPortalServer(BASE_DIR)
    portal_url = args.portal_url.strip()

    try:
        logger.info('Starting PortalFlow pipeline')
        if args.use_demo_portal:
            portal_url = portal_helper.start()
            logger.info('Using built-in demo portal at %s', portal_url)

        if not portal_url:
            parser.error('Provide --portal-url or use --use-demo-portal.')

        tasks = load_tasks(input_path)
        logger.info('Loaded %s task rows from %s', len(tasks), input_path)
        raw_snapshot_path = OUTPUT_DIR / f'{args.output_prefix}_raw_tasks.json'
        write_json(raw_snapshot_path, tasks)
        logger.info('Raw task snapshot exported to %s', raw_snapshot_path)

        results = run_workflow(
            portal_url=portal_url,
            username=args.username,
            password=args.password,
            tasks=tasks,
            download_dir=DOWNLOAD_DIR,
            screenshot_dir=SCREENSHOT_DIR,
            logger=logger,
            headless=not args.headed,
        )

        processed_snapshot_path = OUTPUT_DIR / f'{args.output_prefix}_processed_results.json'
        write_json(processed_snapshot_path, results)
        logger.info('Processed results snapshot exported to %s', processed_snapshot_path)

        report_paths = export_reports(results=results, output_dir=OUTPUT_DIR, prefix=args.output_prefix)
        logger.info('CSV and Excel reports exported successfully.')

        success_count = sum(1 for row in results if row['status'] == 'SUCCESS')
        failed_count = sum(1 for row in results if row['status'] == 'FAILED')

        print('\nPortalFlow pipeline completed successfully.')
        print(f'Portal URL: {portal_url}')
        print(f'Total rows processed: {len(results)}')
        print(f'Successful rows: {success_count}')
        print(f'Failed rows: {failed_count}')
        print(f"Results CSV: {report_paths['results_csv']}")
        print(f"Excel workbook: {report_paths['excel']}")
        print(f"Summary JSON: {report_paths['summary_json']}")
        print(f'Processed snapshot: {processed_snapshot_path}')
        return 0

    except PortalAutomationError as exc:
        logger.error('Automation error: %s', exc)
        print(f'PortalFlow pipeline failed: {exc}')
        return 1
    except Exception as exc:  # noqa: BLE001
        logger.exception('Unexpected error occurred')
        print(f'Unexpected error: {exc}')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
