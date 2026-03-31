from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill


PRIMARY_FILL = PatternFill(fill_type='solid', start_color='1D4ED8', end_color='1D4ED8')
SUCCESS_FILL = PatternFill(fill_type='solid', start_color='166534', end_color='166534')
FAIL_FILL = PatternFill(fill_type='solid', start_color='B91C1C', end_color='B91C1C')
WHITE_FONT = Font(color='FFFFFF', bold=True)


def export_reports(results: list[dict], output_dir: Path, prefix: str) -> dict[str, Path]:
    """Export CSV, Excel, and JSON report files."""
    results_df = pd.DataFrame(results)
    success_df = results_df[results_df['status'] == 'SUCCESS'].copy()
    failed_df = results_df[results_df['status'] == 'FAILED'].copy()

    summary = {
        'total_rows': int(len(results_df)),
        'successful_rows': int(len(success_df)),
        'failed_rows': int(len(failed_df)),
        'downloaded_receipts': int(success_df['download_path'].notna().sum()) if not success_df.empty else 0,
        'error_screenshots': int(failed_df['screenshot_path'].notna().sum()) if not failed_df.empty else 0,
        'total_amount_submitted': float(results_df['amount'].fillna(0).sum()) if not results_df.empty else 0.0,
        'total_amount_successful': float(success_df['amount'].fillna(0).sum()) if not success_df.empty else 0.0,
    }

    paths = {
        'results_csv': output_dir / f'{prefix}_results.csv',
        'success_csv': output_dir / f'{prefix}_successful_rows.csv',
        'failed_csv': output_dir / f'{prefix}_failed_rows.csv',
        'summary_json': output_dir / f'{prefix}_summary.json',
        'excel': output_dir / f'{prefix}.xlsx',
    }

    results_df.to_csv(paths['results_csv'], index=False)
    success_df.to_csv(paths['success_csv'], index=False)
    failed_df.to_csv(paths['failed_csv'], index=False)
    paths['summary_json'].write_text(json.dumps(summary, indent=2), encoding='utf-8')

    with pd.ExcelWriter(paths['excel'], engine='openpyxl') as writer:
        pd.DataFrame([summary]).to_excel(writer, sheet_name='Summary', index=False)
        results_df.to_excel(writer, sheet_name='Results', index=False)
        success_df.to_excel(writer, sheet_name='Successful Rows', index=False)
        failed_df.to_excel(writer, sheet_name='Failed Rows', index=False)

    _style_workbook(paths['excel'])
    return paths


def _style_workbook(path: Path) -> None:
    """Apply simple styles to the exported Excel workbook."""
    workbook = load_workbook(path)
    for sheet in workbook.worksheets:
        for cell in sheet[1]:
            cell.fill = PRIMARY_FILL
            cell.font = WHITE_FONT
        for column_cells in sheet.columns:
            max_length = 0
            column_letter = column_cells[0].column_letter
            for cell in column_cells:
                value = '' if cell.value is None else str(cell.value)
                max_length = max(max_length, len(value))
            sheet.column_dimensions[column_letter].width = min(max_length + 2, 40)

    if 'Successful Rows' in workbook.sheetnames:
        for cell in workbook['Successful Rows'][1]:
            cell.fill = SUCCESS_FILL
            cell.font = WHITE_FONT
    if 'Failed Rows' in workbook.sheetnames:
        for cell in workbook['Failed Rows'][1]:
            cell.fill = FAIL_FILL
            cell.font = WHITE_FONT

    workbook.save(path)
