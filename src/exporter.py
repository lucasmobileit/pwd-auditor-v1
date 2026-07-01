import csv
from pathlib import Path

from loguru import logger

from src.models import AuditReport


def export_to_csv(report: AuditReport, filepath: str):
    """Export the detailed security findings to a CSV file."""
    logger.info(f"Exporting security findings to CSV file: {filepath}")
    try:
        with Path(filepath).open(mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            # Headers
            writer.writerow(["Category", "Item Name", "System / Platform", "Details / Error", "Last Password Change"])

            # 1. High-risk unmanaged accounts
            for acc in report.details.high_risk_unmanaged_accounts:
                writer.writerow(
                    [
                        "High-Risk Unmanaged Account",
                        acc.account_name,
                        acc.system_name or "",
                        "CRITICAL - Default administrative account is not managed/rotated",
                        acc.last_change_date or "",
                    ]
                )

            # 2. Stale accounts
            for acc in report.details.stale_accounts:
                writer.writerow(
                    [
                        "Stale Account",
                        acc.account_name,
                        acc.system_name or "",
                        "Password has not been rotated in the last 30 days",
                        acc.last_change_date or "",
                    ]
                )

            # 3. Misconfigured accounts
            for acc in report.details.misconfigured_accounts:
                details = f"API Enabled: {acc.api_enabled}, CheckPassword: {acc.check_password}, CheckPasswordAfterRelease: {acc.check_password_after_release}"
                writer.writerow(
                    [
                        "Misconfigured Account",
                        acc.account_name,
                        acc.system_name or "",
                        details,
                        acc.last_change_date or "",
                    ]
                )

            # 4. Systems without accounts
            for sys in report.details.systems_without_accounts:
                writer.writerow(
                    [
                        "System without Accounts",
                        sys.system_name,
                        sys.platform or "",
                        "No accounts associated with system (possible DNS/Import issue)",
                        "",
                    ]
                )

            # 5. Failed accounts
            for acc in report.details.failed_accounts:
                writer.writerow(
                    [
                        "Failed Account",
                        acc.account_name,
                        acc.system_name or "",
                        f"Status: {acc.password_status}, Test Result: {acc.last_test_result}",
                        acc.last_change_date or "",
                    ]
                )

            # 6. Failed functional accounts
            for acc in report.details.failed_functional_accounts:
                writer.writerow(
                    [
                        "Failed Functional Account",
                        acc.account_name,
                        acc.system_name or "",
                        f"Status: {acc.password_status}, Test Result: {acc.last_test_result}",
                        acc.last_change_date or "",
                    ]
                )

            # 7. Failed systems
            for sys in report.details.failed_systems:
                writer.writerow(
                    [
                        "Failed System",
                        sys.system_name,
                        sys.platform or "",
                        f"Errors: {sys.has_errors}, Test Result: {sys.last_test_result}",
                        "",
                    ]
                )

            # 8. Unmanaged systems
            for sys in report.details.unmanaged_systems:
                writer.writerow(
                    [
                        "System with Automatic Change Disabled",
                        sys.system_name,
                        sys.platform or "",
                        "Automatic Password Change is Disabled (unmanaged)",
                        "",
                    ]
                )

        logger.info(f"CSV report exported successfully to {filepath}")
    except Exception as e:
        logger.error(f"Error exporting CSV to {filepath}: {e}")
        raise
