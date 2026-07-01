from datetime import UTC, datetime

from loguru import logger

from src.client import BeyondTrustClient
from src.models import (
    AuditDetail,
    AuditReport,
    AuditSummary,
    ManagedAccount,
    ManagedSystem,
)


class BeyondTrustAuditor:
    def __init__(self, client: BeyondTrustClient):
        self.client = client

    def _is_account_failed(self, account: ManagedAccount) -> bool:
        # Determine if an account is in a failed state
        is_pw_failed = bool(account.password_status and account.password_status.lower() == "failed")
        is_test_failed = bool(account.last_test_result and "success" not in account.last_test_result.lower())
        return is_pw_failed or is_test_failed

    def _is_account_stale(self, account: ManagedAccount) -> bool:
        # Determine if password hasn't been changed for more than 30 days
        if not account.last_change_date:
            return True
        try:
            cleaned = account.last_change_date
            if cleaned.endswith("Z"):
                cleaned = cleaned[:-1] + "+00:00"
            dt = datetime.fromisoformat(cleaned)
            diff = datetime.now() - dt if dt.tzinfo is None else datetime.now(UTC) - dt
            return diff.days > 30
        except Exception as e:
            logger.warning(
                f"Error parsing last_change_date '{account.last_change_date}' for account {account.account_name}: {e}"
            )
            return True

    def _is_system_failed(self, system: ManagedSystem) -> bool:
        # Determine if a system is in a failed state
        is_sys_failed = bool(system.has_errors)
        is_test_failed = bool(system.last_test_result and "success" not in system.last_test_result.lower())
        return is_sys_failed or is_test_failed

    async def run_audit(self) -> AuditReport:
        logger.info("Starting BeyondTrust Password Safe configuration audit...")

        # 1. Fetch data from client
        accounts = await self.client.get_managed_accounts()
        functional_accounts = await self.client.get_functional_accounts()
        systems = await self.client.get_managed_systems()
        rules_map = await self.client.get_password_rules()

        # 2. Populate password policy names for systems
        for s in systems:
            if s.password_rule_id is not None and s.password_rule_id in rules_map:
                s.password_policy_name = rules_map[s.password_rule_id]

        # 3. Categorize Accounts & Systems
        standard_accounts = accounts

        unmanaged_accounts = [a for a in standard_accounts if not a.auto_management]
        managed_standard_accounts = [a for a in standard_accounts if a.auto_management]

        unmanaged_systems = [s for s in systems if not s.auto_management]
        managed_systems = [s for s in systems if s.auto_management]

        # 4. Match systems to accounts to check if any system has NO accounts
        system_names_with_accounts = {a.system_name.lower() for a in accounts if a.system_name}
        system_ids_with_accounts = {
            a.raw_data.get("SystemId") for a in accounts if a.raw_data and a.raw_data.get("SystemId")
        }

        systems_without_accounts = []
        for s in systems:
            has_acct = False
            if s.system_name.lower() in system_names_with_accounts or s.system_id in system_ids_with_accounts:
                has_acct = True
            if not has_acct:
                systems_without_accounts.append(s)

        # 5. Analyze Misconfigured and Stale elements
        # Misconfigured Accounts: API Enabled == Disabled OR Password Check == Disabled OR Release Check == Disabled
        misconfigured_accounts = []
        for a in managed_standard_accounts:
            if not a.check_password or not a.check_password_after_release or not a.api_enabled:
                misconfigured_accounts.append(a)

        # High-risk unmanaged default accounts: admin, administrator, root, test, guest, convidado
        high_risk_names = {"admin", "administrator", "root", "test", "teste", "guest", "convidado"}
        high_risk_unmanaged_accounts = [a for a in unmanaged_accounts if a.account_name.lower() in high_risk_names]

        failed_accounts = [a for a in managed_standard_accounts if self._is_account_failed(a)]
        stale_accounts = [a for a in managed_standard_accounts if self._is_account_stale(a)]

        healthy_managed_accounts = [
            a
            for a in managed_standard_accounts
            if not self._is_account_failed(a) and not self._is_account_stale(a) and a not in misconfigured_accounts
        ]

        # Analyze Functional Accounts
        failed_functional_accounts = [a for a in functional_accounts if self._is_account_failed(a)]
        healthy_functional_accounts = [a for a in functional_accounts if not self._is_account_failed(a)]

        # Analyze Systems
        failed_systems = [s for s in systems if self._is_system_failed(s)]
        healthy_managed_systems = [
            s for s in managed_systems if not self._is_system_failed(s) and s not in systems_without_accounts
        ]

        # 6. Calculate Posture Score
        total_monitored = len(managed_standard_accounts) + len(functional_accounts) + len(managed_systems)
        total_healthy = len(healthy_managed_accounts) + len(healthy_functional_accounts) + len(healthy_managed_systems)

        posture_score = round((total_healthy / total_monitored) * 100.0, 2) if total_monitored > 0 else 100.0

        # 7. Build Report
        summary = AuditSummary(
            total_managed_accounts=len(managed_standard_accounts),
            healthy_managed_accounts=len(healthy_managed_accounts),
            failed_managed_accounts=len(failed_accounts),
            unmanaged_accounts=len(unmanaged_accounts),
            stale_managed_accounts=len(stale_accounts),
            misconfigured_accounts=len(misconfigured_accounts),
            total_managed_systems=len(managed_systems),
            healthy_managed_systems=len(healthy_managed_systems),
            failed_managed_systems=len(failed_systems),
            unmanaged_systems=len(unmanaged_systems),
            systems_without_accounts=len(systems_without_accounts),
            total_functional_accounts=len(functional_accounts),
            failed_functional_accounts=len(failed_functional_accounts),
            high_risk_unmanaged_accounts=len(high_risk_unmanaged_accounts),
            overall_posture_score=posture_score,
        )

        details = AuditDetail(
            failed_accounts=failed_accounts,
            unmanaged_accounts=unmanaged_accounts,
            stale_accounts=stale_accounts,
            misconfigured_accounts=misconfigured_accounts,
            failed_systems=failed_systems,
            unmanaged_systems=unmanaged_systems,
            systems_without_accounts=systems_without_accounts,
            managed_systems=managed_systems,
            failed_functional_accounts=failed_functional_accounts,
            high_risk_unmanaged_accounts=high_risk_unmanaged_accounts,
        )

        report = AuditReport(
            timestamp=datetime.now(UTC),
            summary=summary,
            details=details,
        )

        logger.info(
            f"Audit complete. Posture Score: {posture_score}%. "
            f"Failed accounts: {len(failed_accounts)}, "
            f"Failed systems: {len(failed_systems)}, "
            f"Failed functional accounts: {len(failed_functional_accounts)}."
        )

        return report
