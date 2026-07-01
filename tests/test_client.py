from unittest.mock import AsyncMock, patch

import pytest

from src.client import BeyondTrustClient


@pytest.mark.asyncio
async def test_client_mock_mode():
    client = BeyondTrustClient(mock=True)
    async with client as c:
        accounts = await c.get_managed_accounts()
        func_accounts = await c.get_functional_accounts()
        systems = await c.get_managed_systems()

        assert len(accounts) == 3
        assert accounts[0].account_name == "admin_service"
        assert len(func_accounts) == 3
        assert func_accounts[0].account_name == "btadmin"
        assert len(systems) == 4
        assert systems[0].system_name == "SRV-APP-01"


@pytest.mark.asyncio
async def test_client_real_api_success():
    client = BeyondTrustClient(mock=False)

    with (
        patch.object(client.client, "post") as mock_post,
        patch.object(client.client, "get") as mock_get,
    ):
        # Mock SignAppIn
        mock_post.return_value = AsyncMock(status_code=200)

        # Mock GetAccounts (Summary List and then Detailed Fetch)
        mock_get.side_effect = [
            AsyncMock(
                status_code=200,
                json=lambda: [
                    {
                        "AccountId": 10,
                        "AccountName": "real_user",
                        "SystemName": "REAL-SYS",
                        "AutoManagement": True,
                        "PasswordStatus": "Success",
                        "LastChangeDate": "2026-06-30T10:00:00Z",
                        "NextChangeDate": "2026-07-30T10:00:00Z",
                        "LastTestResult": "Success",
                        "IsFunctional": False,
                    }
                ],
            ),
            AsyncMock(
                status_code=200,
                json=lambda: {
                    "ManagedAccountID": 10,
                    "AccountName": "real_user",
                    "AutoManagementFlag": True,
                    "PasswordStatus": "Success",
                    "LastChangeDate": "2026-06-30T10:00:00Z",
                    "ApiEnabled": True,
                    "CheckPasswordFlag": True,
                    "ChangePasswordAfterAnyReleaseFlag": True,
                },
            ),
        ]

        async with client as c:
            accounts = await c.get_managed_accounts()
            assert len(accounts) == 1
            assert accounts[0].account_name == "real_user"
            assert accounts[0].account_id == 10

        # Verify Signout was called (SignAppIn + Signout = 2 calls)
        assert mock_post.call_count == 2
