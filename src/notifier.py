import httpx
from loguru import logger

from src.models import AuditReport


async def send_webhook_notification(report: AuditReport, webhook_url: str):
    """Send audit report summary to Slack or Microsoft Teams webhook."""
    summary = report.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")

    # Check if the overall posture score requires attention
    score_emoji = "🟢"
    if report.summary.overall_posture_score < 50.0:
        score_emoji = "🔴"
    elif report.summary.overall_posture_score < 80.0:
        score_emoji = "🟡"

    text = (
        f"🛡️ *BeyondTrust Password Safe Configuration Audit*\n"
        f"Timestamp: `{summary}`\n"
        f"Overall Posture Score: {score_emoji} *{report.summary.overall_posture_score}%*\n\n"
        f"*Accounts (Standard)*:\n"
        f"• Total: {report.summary.total_managed_accounts}\n"
        f"• Healthy: {report.summary.healthy_managed_accounts}\n"
        f"• Stale (>30d): {report.summary.stale_managed_accounts}\n"
        f"• Misconfigured: {report.summary.misconfigured_accounts}\n"
        f"• Unmanaged: {report.summary.unmanaged_accounts}\n"
        f"• *High-risk Unmanaged (CRITICAL)*: {report.summary.high_risk_unmanaged_accounts}\n\n"
        f"*Systems*:\n"
        f"• Total: {report.summary.total_managed_systems}\n"
        f"• Healthy: {report.summary.healthy_managed_systems}\n"
        f"• Systems without Accounts (DNS issue): {report.summary.systems_without_accounts}\n"
        f"• Automatic Password Change Disabled: {report.summary.unmanaged_systems}\n\n"
        f"*Functional Accounts*:\n"
        f"• Total: {report.summary.total_functional_accounts}\n"
        f"• Failed: {report.summary.failed_functional_accounts}\n"
    )

    # Append critical alerts if any
    alerts = []
    if report.summary.high_risk_unmanaged_accounts > 0:
        alerts.append(f"⚠️ *{report.summary.high_risk_unmanaged_accounts}* high-risk unmanaged accounts found!")
    if report.summary.systems_without_accounts > 0:
        alerts.append(f"⚠️ *{report.summary.systems_without_accounts}* systems without accounts (possible DNS issue)!")
    if (
        report.summary.failed_managed_accounts > 0
        or report.summary.failed_managed_systems > 0
        or report.summary.failed_functional_accounts > 0
    ):
        alerts.append("⚠️ Failed accounts, functional accounts, or systems detected!")

    if alerts:
        text += "\n🔥 *CRITICAL ALERTS*:\n" + "\n".join(alerts)

    # Send request (includes 'text' for Slack/Teams and 'content' for Discord)
    payload = {"text": text, "content": text}
    logger.info(f"Sending webhook notification to {webhook_url}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=payload, timeout=10.0)
            if response.status_code >= 400:
                logger.error(f"Failed to send webhook. Status: {response.status_code}, Response: {response.text}")
            else:
                logger.info("Webhook notification sent successfully.")
    except Exception as e:
        logger.error(f"Error sending webhook: {e}")
