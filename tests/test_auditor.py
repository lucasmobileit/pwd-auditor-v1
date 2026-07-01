from datetime import datetime
from unittest.mock import AsyncMock

import pytest

from src.auditor import BeyondTrustAuditor
from src.models import ManagedAccount, ManagedSystem


@pytest.mark.asyncio
async def test_auditor_mock_data():
    # Arrange
    client = AsyncMock()
    fresh_date = datetime.now().isoformat()
    # Mock return values for client
    client.get_password_rules.return_value = {
        0: "Default Password Policy",
        2: "Windows Password Policy",
        3: "Linux Password Policy",
    }
    client.get_managed_accounts.return_value = [
        ManagedAccount(
            AccountId=1,
            AccountName="acc1",
            SystemName="sys1",
            AutoManagement=True,
            PasswordStatus="Success",
            LastChangeDate=fresh_date,
        ),
        ManagedAccount(
            AccountId=2,
            AccountName="acc2",
            SystemName="sys1",
            AutoManagement=True,
            PasswordStatus="Failed",
            LastChangeDate=fresh_date,
        ),
        ManagedAccount(
            AccountId=3,
            AccountName="admin",
            SystemName="sys2",
            AutoManagement=False,
            PasswordStatus="Success",
            LastChangeDate=fresh_date,
        ),
        ManagedAccount(
            AccountId=5,
            AccountName="acc_stale",
            SystemName="sys1",
            AutoManagement=True,
            PasswordStatus="Success",
            LastChangeDate="2020-01-01T00:00:00",
        ),
        ManagedAccount(
            AccountId=6,
            AccountName="acc_misconfigured",
            SystemName="sys1",
            AutoManagement=True,
            PasswordStatus="Success",
            LastChangeDate=fresh_date,
            ApiEnabled=False,
        ),
    ]
    client.get_functional_accounts.return_value = [
        ManagedAccount(
            AccountId=4,
            AccountName="func1",
            SystemName="sys2",
            AutoManagement=True,
            PasswordStatus="Failed",
            IsFunctional=True,
        ),
    ]
    client.get_managed_systems.return_value = [
        ManagedSystem(
            SystemId=101,
            SystemName="sys1",
            Platform="Linux",
            HasErrors=False,
            AutoManagement=True,
        ),
        ManagedSystem(
            SystemId=102,
            SystemName="sys2",
            Platform="Windows",
            HasErrors=True,
            AutoManagement=True,
        ),
        ManagedSystem(
            SystemId=103,
            SystemName="sys_empty",
            Platform="Linux",
            HasErrors=False,
            AutoManagement=True,
            CheckPassword=False,
        ),
        ManagedSystem(
            SystemId=104,
            SystemName="sys_unmanaged",
            Platform="Linux",
            HasErrors=False,
            AutoManagement=False,
        ),
    ]

    auditor = BeyondTrustAuditor(client)

    # Act
    report = await auditor.run_audit()

    # Assert
    # Total Monitored:
    # - Managed Standard Accounts: 4 (acc1, acc2, acc_stale, acc_misconfigured)
    # - Functional Accounts: 1 (func1)
    # - Managed Systems: 3 (sys1, sys2, sys_empty)
    # Total monitored = 8
    #
    # Healthy Monitored:
    # - Standard: acc1 (1)
    # - Functional: 0 (func1 is failed)
    # - Systems: sys1 (1)
    # Total healthy = 2
    # Score = 2 / 8 * 100 = 25.0%

    summary = report.summary
    assert summary.total_managed_accounts == 4
    assert summary.healthy_managed_accounts == 1
    assert summary.failed_managed_accounts == 1
    assert summary.stale_managed_accounts == 1
    assert summary.misconfigured_accounts == 1
    assert summary.unmanaged_accounts == 1
    assert summary.high_risk_unmanaged_accounts == 1
    assert summary.total_managed_systems == 3
    assert summary.healthy_managed_systems == 1
    assert summary.failed_managed_systems == 1
    assert summary.unmanaged_systems == 1
    assert summary.systems_without_accounts == 2
    assert summary.total_functional_accounts == 1
    assert summary.failed_functional_accounts == 1
    assert summary.overall_posture_score == 25.0

    details = report.details
    assert len(details.failed_accounts) == 1
    assert details.failed_accounts[0].account_name == "acc2"
    assert len(details.unmanaged_accounts) == 1
    assert details.unmanaged_accounts[0].account_name == "admin"
    assert len(details.stale_accounts) == 1
    assert details.stale_accounts[0].account_name == "acc_stale"
    assert len(details.misconfigured_accounts) == 1
    assert details.misconfigured_accounts[0].account_name == "acc_misconfigured"
    assert len(details.failed_systems) == 1
    assert details.failed_systems[0].system_name == "sys2"
    assert len(details.unmanaged_systems) == 1
    assert details.unmanaged_systems[0].system_name == "sys_unmanaged"
    assert len(details.systems_without_accounts) == 2
    assert details.systems_without_accounts[0].system_name == "sys_empty"
    assert len(details.managed_systems) == 3
    assert len(details.high_risk_unmanaged_accounts) == 1
    assert details.high_risk_unmanaged_accounts[0].account_name == "admin"
    assert len(details.failed_functional_accounts) == 1
    assert details.failed_functional_accounts[0].account_name == "func1"
