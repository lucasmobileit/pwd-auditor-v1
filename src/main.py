import asyncio
import json

import uvicorn
from fastapi import FastAPI, HTTPException
from typer import Typer

from src.auditor import BeyondTrustAuditor
from src.client import BeyondTrustClient
from src.config import settings
from src.exporter import export_to_csv
from src.notifier import send_webhook_notification

# Initialize FastAPI app
app = FastAPI(
    title="BeyondTrust Password Safe Config Auditor",
    description="API for point-in-time auditing of Password Safe configurations.",
    version="0.1.0",
)

# Initialize Typer CLI
cli = Typer(help="CLI tool for auditing BeyondTrust Password Safe configuration.")


@app.get("/audit", summary="Runs a point-in-time security configuration audit")
async def run_web_audit():
    try:
        async with BeyondTrustClient() as client:
            auditor = BeyondTrustAuditor(client)
            report = await auditor.run_audit()
            webhook_url = settings.BEYONDTRUST_WEBHOOK_URL
            if webhook_url:
                await send_webhook_notification(report, webhook_url)
            return report.model_dump()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error executing audit: {e!s}") from e


@cli.command("run")
def run_cli_audit(
    json_output: bool = False,
    mock: bool = False,
    csv_output: str | None = None,
):
    """Run a point-in-time configuration audit and print results."""

    async def _run():
        try:
            async with BeyondTrustClient(mock=mock) as client:
                auditor = BeyondTrustAuditor(client)
                report = await auditor.run_audit()

                if csv_output:
                    export_to_csv(report, csv_output)

                webhook_url = settings.BEYONDTRUST_WEBHOOK_URL
                if webhook_url:
                    await send_webhook_notification(report, webhook_url)

                if json_output:
                    print(json.dumps(report.model_dump(mode="json"), indent=2))
                else:
                    summary = report.summary
                    print("\n" + "=" * 55)
                    print(f"BEYONDTRUST PASSWORD SAFE AUDIT REPORT ({report.timestamp.isoformat()})")
                    print("=" * 55)
                    print(f"Overall Posture Score: {summary.overall_posture_score}%")
                    print("-" * 55)
                    print("Managed Accounts (Standard):")
                    print(f"  - Total:   {summary.total_managed_accounts}")
                    print(f"  - Healthy: {summary.healthy_managed_accounts}")
                    print(f"  - Failed:  {summary.failed_managed_accounts}")
                    print(f"  - Stale (changed > 30 days ago): {summary.stale_managed_accounts}")
                    print(f"  - Misconfigured (API or Release Check disabled): {summary.misconfigured_accounts}")
                    print(
                        f"  - High-risk Unmanaged Default Accounts (CRITICAL): {summary.high_risk_unmanaged_accounts}"
                    )
                    print(f"  - Unmanaged (excluded from score): {summary.unmanaged_accounts}")
                    print("-" * 55)
                    print("Functional Accounts:")
                    print(f"  - Total:   {summary.total_functional_accounts}")
                    print(f"  - Failed:  {summary.failed_functional_accounts}")
                    print("-" * 55)
                    print("Managed Systems:")
                    print(f"  - Total:   {summary.total_managed_systems}")
                    print(f"  - Healthy: {summary.healthy_managed_systems}")
                    print(f"  - Failed:  {summary.failed_managed_systems}")
                    print(f"  - Automatic Password Change Disabled: {summary.unmanaged_systems}")
                    print(f"  - Systems without Accounts (Possible DNS issue): {summary.systems_without_accounts}")
                    print("=" * 55)

                    if len(report.details.failed_accounts) > 0:
                        print("\n[!] Failed Accounts Details:")
                        for acc in report.details.failed_accounts:
                            print(
                                f"  - {acc.account_name} on {acc.system_name} "
                                f"(Last change: {acc.last_change_date}, Test result: {acc.last_test_result})"
                            )

                    if len(report.details.stale_accounts) > 0:
                        print("\n[!] Stale Accounts Details (Changed > 30 days ago):")
                        for acc in report.details.stale_accounts:
                            print(f"  - {acc.account_name} on {acc.system_name} (Last change: {acc.last_change_date})")

                    if len(report.details.misconfigured_accounts) > 0:
                        print("\n[!] Misconfigured Accounts Details (Password Check, Release Check, or API disabled):")
                        for acc in report.details.misconfigured_accounts:
                            print(
                                f"  - {acc.account_name} on {acc.system_name} "
                                f"(API Enabled: {acc.api_enabled}, CheckPassword: {acc.check_password}, CheckPasswordAfterRelease: {acc.check_password_after_release})"
                            )

                    if len(report.details.high_risk_unmanaged_accounts) > 0:
                        print("\n[!] CRITICAL - High-risk Unmanaged Default Accounts (Auto-management Disabled):")
                        for acc in report.details.high_risk_unmanaged_accounts:
                            print(f"  - {acc.account_name} on {acc.system_name} (Auto-management is Disabled!)")

                    if len(report.details.failed_functional_accounts) > 0:
                        print("\n[!] Failed Functional Accounts Details:")
                        for acc in report.details.failed_functional_accounts:
                            print(
                                f"  - {acc.account_name} on {acc.system_name} "
                                f"(Last change: {acc.last_change_date}, Test result: {acc.last_test_result})"
                            )

                    if len(report.details.failed_systems) > 0:
                        print("\n[!] Failed Systems Details:")
                        for sys in report.details.failed_systems:
                            print(f"  - {sys.system_name} ({sys.platform}) (Test result: {sys.last_test_result})")

                    if len(report.details.unmanaged_systems) > 0:
                        print("\n[!] Systems with Automatic Password Change Disabled (CRITICAL):")
                        for sys in report.details.unmanaged_systems:
                            print(f"  - {sys.system_name} ({sys.platform}) (Auto-management is Disabled)")

                    if len(report.details.managed_systems) > 0:
                        print("\n[i] Active Managed Systems & Password Policies:")
                        for sys in report.details.managed_systems:
                            policy = sys.password_policy_name or f"Policy ID {sys.password_rule_id}"
                            print(f"  - {sys.system_name} ({sys.platform}) -> Password Policy: {policy}")

                    if len(report.details.systems_without_accounts) > 0:
                        print("\n[!] Systems without Accounts (Possible DNS issue):")
                        for sys in report.details.systems_without_accounts:
                            print(f"  - {sys.system_name} ({sys.platform}) (No accounts associated)")

                    if len(report.details.unmanaged_accounts) > 0:
                        print("\n[!] Unmanaged Accounts Details:")
                        for acc in report.details.unmanaged_accounts:
                            print(f"  - {acc.account_name} on {acc.system_name} (Auto-management is Disabled)")
                    print()
        except Exception as e:
            print(f"Error executing audit: {e}")
            raise SystemExit(1) from e

    asyncio.run(_run())


@cli.command("serve")
def run_api_server():
    """Start the FastAPI HTTP server."""
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)


if __name__ == "__main__":
    cli()
