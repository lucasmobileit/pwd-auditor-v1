import asyncio

import httpx
from loguru import logger

from src.config import settings
from src.models import ManagedAccount, ManagedSystem


class BeyondTrustClient:
    def __init__(self, mock: bool | None = None):
        self.base_url = settings.BEYONDTRUST_API_URL.rstrip("/")
        self.api_key = settings.BEYONDTRUST_API_KEY
        self.runas_user = settings.BEYONDTRUST_RUNAS_USER
        self.timeout = settings.BEYONDTRUST_TIMEOUT

        # Enable mock mode if explicitly requested or if using the mock URL
        if mock is not None:
            self.mock = mock
        else:
            self.mock = "mock-beyondtrust.local" in self.base_url

        # Prepare auth header
        self.auth_header = f"PS-Auth key={self.api_key}; runas={self.runas_user};"

        # Initialize httpx AsyncClient
        self.client = httpx.AsyncClient(
            headers={
                "Authorization": self.auth_header,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=self.timeout,
            follow_redirects=True,
        )

        self.session_active = False

    async def __aenter__(self):
        await self.sign_in()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.sign_out()
        await self.client.aclose()

    async def sign_in(self) -> bool:
        if self.mock:
            logger.info("Mock BeyondTrust Client: Signed in successfully.")
            self.session_active = True
            return True

        url = f"{self.base_url}/Auth/SignAppIn"
        logger.info(f"Signing in to BeyondTrust at {url} as {self.runas_user}")
        try:
            response = await self.client.post(url)
            if response.status_code == 200:
                logger.info("Signed in successfully to BeyondTrust API.")
                self.session_active = True
                return True
            logger.error(f"Failed to sign in. Status: {response.status_code}, Response: {response.text}")
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Error signing in to BeyondTrust: {e}")
            raise

    async def sign_out(self) -> bool:
        if not self.session_active:
            return True

        if self.mock:
            logger.info("Mock BeyondTrust Client: Signed out successfully.")
            self.session_active = False
            return True

        url = f"{self.base_url}/Auth/Signout"
        logger.info("Signing out from BeyondTrust")
        try:
            response = await self.client.post(url)
            if response.status_code == 200:
                logger.info("Signed out successfully.")
                self.session_active = False
                return True
            logger.warning(f"Signout returned status: {response.status_code}, Response: {response.text}")
            return False
        except Exception as e:
            logger.warning(f"Error during signout: {e}")
            return False

    async def get_managed_accounts(self) -> list[ManagedAccount]:
        if self.mock:
            logger.info("Mocking get_managed_accounts call")
            # Return realistic mock accounts
            mock_data = [
                # Healthy Standard Account
                {
                    "AccountId": 1,
                    "AccountName": "admin_service",
                    "SystemName": "SRV-APP-01",
                    "AutoManagement": True,
                    "PasswordStatus": "Success",
                    "LastChangeDate": "2026-06-30T10:00:00Z",
                    "NextChangeDate": "2026-07-30T10:00:00Z",
                    "LastTestResult": "Success",
                    "IsFunctional": False,
                },
                # Failed Standard Account
                {
                    "AccountId": 2,
                    "AccountName": "admin_db",
                    "SystemName": "SRV-DB-01",
                    "AutoManagement": True,
                    "PasswordStatus": "Failed",
                    "LastChangeDate": "2026-05-15T09:00:00Z",
                    "NextChangeDate": "2026-06-15T09:00:00Z",
                    "LastTestResult": "Connection Timeout",
                    "IsFunctional": False,
                },
                # Unmanaged Standard Account
                {
                    "AccountId": 3,
                    "AccountName": "temp_admin",
                    "SystemName": "SRV-APP-02",
                    "AutoManagement": False,
                    "PasswordStatus": "Success",
                    "LastChangeDate": "2026-06-01T08:00:00Z",
                    "NextChangeDate": None,
                    "LastTestResult": "Success",
                    "IsFunctional": False,
                },
            ]
            return [ManagedAccount.model_validate(x) for x in mock_data]

        url = f"{self.base_url}/ManagedAccounts"
        logger.info(f"Fetching managed accounts from {url}")
        try:
            response = await self.client.get(url)
            if response.status_code == 200:
                data = response.json()
                accounts = data.get("results", data.get("items", [])) if isinstance(data, dict) else data

                async def fetch_detail(acc_summary: dict):
                    acc_id = acc_summary.get("AccountId") or acc_summary.get("ManagedAccountID")
                    if not acc_id:
                        return acc_summary
                    detail_url = f"{self.base_url}/ManagedAccounts/{acc_id}"
                    try:
                        res_detail = await self.client.get(detail_url)
                        if res_detail.status_code == 200:
                            detail_data = res_detail.json()
                            if "SystemName" in acc_summary and "SystemName" not in detail_data:
                                detail_data["SystemName"] = acc_summary["SystemName"]
                            return detail_data
                    except Exception as e:
                        logger.warning(f"Error fetching detailed account {acc_id}: {e}")
                    return acc_summary

                # Fetch all details concurrently
                detailed_accounts = await asyncio.gather(*(fetch_detail(x) for x in accounts))

                res = []
                for x in detailed_accounts:
                    model = ManagedAccount.model_validate(x)
                    model.raw_data = x
                    res.append(model)
                return res
            logger.error(f"Failed to fetch managed accounts. Status: {response.status_code}, Response: {response.text}")
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Error fetching managed accounts: {e}")
            raise

    async def get_functional_accounts(self) -> list[ManagedAccount]:
        if self.mock:
            logger.info("Mocking get_functional_accounts call")
            mock_data = [
                {
                    "FunctionalAccountID": 51,
                    "PlatformID": 25,
                    "DomainName": "bunker.lab",
                    "AccountName": "btadmin",
                    "DisplayName": "BT Functional Account_AD",
                    "Description": "",
                    "ElevationCommand": None,
                    "SystemReferenceCount": 4,
                    "TenantID": None,
                    "IsFunctional": True,
                },
                {
                    "FunctionalAccountID": 52,
                    "PlatformID": 26,
                    "DomainName": "bunker.lab",
                    "AccountName": "btadmin_db",
                    "DisplayName": "BT Functional Account_DB",
                    "Description": "",
                    "ElevationCommand": None,
                    "SystemReferenceCount": 1,
                    "TenantID": None,
                    "IsFunctional": True,
                },
                {
                    "FunctionalAccountID": 53,
                    "PlatformID": 27,
                    "DomainName": "bunker.lab",
                    "AccountName": "btadmin_mail",
                    "DisplayName": "BT Functional Account_Mail",
                    "Description": "",
                    "ElevationCommand": None,
                    "SystemReferenceCount": 1,
                    "TenantID": None,
                    "IsFunctional": True,
                },
            ]
            return [ManagedAccount.model_validate(x) for x in mock_data]

        url = f"{self.base_url}/FunctionalAccounts"
        logger.info(f"Fetching functional accounts from {url}")
        try:
            response = await self.client.get(url)
            if response.status_code == 200:
                data = response.json()
                accounts = data.get("results", data.get("items", [])) if isinstance(data, dict) else data
                result = []
                for x in accounts:
                    obj = ManagedAccount.model_validate(x)
                    obj.is_functional = True
                    obj.raw_data = x
                    result.append(obj)
                return result
            logger.error(
                f"Failed to fetch functional accounts. Status: {response.status_code}, Response: {response.text}"
            )
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Error fetching functional accounts: {e}")
            raise

    async def get_managed_systems(self) -> list[ManagedSystem]:
        if self.mock:
            logger.info("Mocking get_managed_systems call")
            # Return realistic mock systems
            mock_data = [
                # Healthy system
                {
                    "SystemId": 101,
                    "SystemName": "SRV-APP-01",
                    "DnsName": "srv-app-01.local",
                    "Platform": "Windows Server",
                    "AutoManagement": True,
                    "LastTestResult": "Success",
                    "HasErrors": False,
                },
                # Healthy system
                {
                    "SystemId": 102,
                    "SystemName": "SRV-AD-01",
                    "DnsName": "srv-ad-01.local",
                    "Platform": "Active Directory",
                    "AutoManagement": True,
                    "LastTestResult": "Success",
                    "HasErrors": False,
                },
                # Failed system
                {
                    "SystemId": 103,
                    "SystemName": "SRV-DB-01",
                    "DnsName": "srv-db-01.local",
                    "Platform": "Linux PostgreSQL",
                    "AutoManagement": True,
                    "LastTestResult": "Connection Refused",
                    "HasErrors": True,
                },
                # Failed system
                {
                    "SystemId": 104,
                    "SystemName": "SRV-MAIL-01",
                    "DnsName": "srv-mail-01.local",
                    "Platform": "Linux SMTP",
                    "AutoManagement": True,
                    "LastTestResult": "Network Unreachable",
                    "HasErrors": True,
                },
            ]
            return [ManagedSystem.model_validate(x) for x in mock_data]

        url = f"{self.base_url}/ManagedSystems"
        logger.info(f"Fetching managed systems from {url}")
        try:
            response = await self.client.get(url)
            if response.status_code == 200:
                data = response.json()
                systems = data.get("results", data.get("items", [])) if isinstance(data, dict) else data
                # Populate raw_data in Pydantic models to keep track of fields
                res = []
                for x in systems:
                    model = ManagedSystem.model_validate(x)
                    model.raw_data = x
                    res.append(model)
                return res
            logger.error(f"Failed to fetch managed systems. Status: {response.status_code}, Response: {response.text}")
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Error fetching managed systems: {e}")
            raise

    async def get_password_rules(self) -> dict[int, str]:
        if self.mock:
            return {
                0: "Default Password Policy",
                2: "Windows Password Policy",
                3: "Linux Password Policy",
                4: "Legacy Devices Policy",
                5: "Web Password Policy",
            }

        url = f"{self.base_url}/PasswordRules"
        logger.info(f"Fetching password rules from {url}")
        try:
            response = await self.client.get(url)
            if response.status_code == 200:
                data = response.json()
                rules = data.get("results", data.get("items", [])) if isinstance(data, dict) else data
                rules_map = {}
                for r in rules:
                    rule_id = r.get("PasswordRuleID")
                    title = r.get("Title") or r.get("Name") or r.get("Description") or f"Policy {rule_id}"
                    if rule_id is not None:
                        rules_map[rule_id] = title
                return rules_map
            logger.error(f"Failed to fetch password rules. Status: {response.status_code}, Response: {response.text}")
            return {}
        except Exception as e:
            logger.warning(f"Error fetching password rules: {e}")
            return {}
