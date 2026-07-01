from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class ManagedAccount(BaseModel):
    account_id: int = Field(
        validation_alias=AliasChoices("AccountId", "ManagedAccountID", "FunctionalAccountID"), default=0
    )
    account_name: str = Field(alias="AccountName")
    system_name: str | None = Field(validation_alias=AliasChoices("SystemName", "DomainName"), default=None)
    auto_management: bool = Field(alias="AutoManagement", default=True)
    password_status: str | None = Field(alias="PasswordStatus", default=None)
    last_change_date: str | None = Field(alias="LastChangeDate", default=None)
    next_change_date: str | None = Field(alias="NextChangeDate", default=None)
    last_test_result: str | None = Field(alias="LastTestResult", default=None)
    is_functional: bool = Field(alias="IsFunctional", default=False)
    api_enabled: bool = Field(validation_alias=AliasChoices("APIEnabled", "ApiEnabled", "api_enabled"), default=True)
    check_password: bool = Field(validation_alias=AliasChoices("CheckPassword", "check_password"), default=True)
    check_password_after_release: bool = Field(
        validation_alias=AliasChoices(
            "CheckPasswordAfterRelease", "ChangePasswordAfterAnyReleaseFlag", "ChangePasswordAfterAnyRelease"
        ),
        default=True,
    )
    raw_data: dict[str, Any] = Field(default_factory=dict, exclude=True)

    model_config = ConfigDict(populate_by_name=True)


class ManagedSystem(BaseModel):
    system_id: int = Field(validation_alias=AliasChoices("SystemId", "ManagedSystemID"), default=0)
    system_name: str = Field(alias="SystemName")
    dns_name: str | None = Field(alias="DnsName", default=None)
    platform: str | None = Field(alias="Platform", default=None)
    auto_management: bool = Field(validation_alias=AliasChoices("AutoManagement", "AutoManagementFlag"), default=True)
    check_password: bool = Field(validation_alias=AliasChoices("CheckPassword", "CheckPasswordFlag"), default=True)
    change_password_after_release: bool = Field(
        validation_alias=AliasChoices("ChangePasswordAfterAnyRelease", "ChangePasswordAfterAnyReleaseFlag"),
        default=True,
    )
    functional_account_id: int | None = Field(
        validation_alias=AliasChoices("FunctionalAccountId", "FunctionalAccountID"), default=None
    )
    password_rule_id: int | None = Field(
        validation_alias=AliasChoices("PasswordRuleID", "password_rule_id"), default=None
    )
    password_policy_name: str | None = Field(default=None)
    last_test_result: str | None = Field(alias="LastTestResult", default=None)
    has_errors: bool = Field(alias="HasErrors", default=False)
    raw_data: dict[str, Any] = Field(default_factory=dict, exclude=True)

    model_config = ConfigDict(populate_by_name=True)


class AuditSummary(BaseModel):
    total_managed_accounts: int
    healthy_managed_accounts: int
    failed_managed_accounts: int
    unmanaged_accounts: int
    stale_managed_accounts: int
    misconfigured_accounts: int
    total_managed_systems: int
    healthy_managed_systems: int
    failed_managed_systems: int
    unmanaged_systems: int
    systems_without_accounts: int
    total_functional_accounts: int
    failed_functional_accounts: int
    high_risk_unmanaged_accounts: int
    overall_posture_score: float  # Percentage of healthy items (0.0 to 100.0)


class AuditDetail(BaseModel):
    failed_accounts: list[ManagedAccount]
    unmanaged_accounts: list[ManagedAccount]
    stale_accounts: list[ManagedAccount]
    misconfigured_accounts: list[ManagedAccount]
    failed_systems: list[ManagedSystem]
    unmanaged_systems: list[ManagedSystem]
    systems_without_accounts: list[ManagedSystem]
    managed_systems: list[ManagedSystem]
    failed_functional_accounts: list[ManagedAccount]
    high_risk_unmanaged_accounts: list[ManagedAccount]


class AuditReport(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    summary: AuditSummary
    details: AuditDetail
