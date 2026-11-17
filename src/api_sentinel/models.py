"""Validated data exchanged by the Week 12 core functions."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Operation(Record):
    operation_id: str
    method: str
    path: str
    security: list[dict[str, list[str]]]
    allows_anonymous: bool
    parameters: list[dict]
    responses: dict


class ApiInventory(Record):
    title: str
    openapi_version: str
    operations: list[Operation]
    schemas: dict
    security_schemes: dict
    warnings: list[str]


class AccessRule(Record):
    path: str = Field(pattern=r"^/api/")
    access: Literal["public", "owner", "authenticated", "admin"]
    forbidden_fields: list[str] = Field(default_factory=list)


class AccessPolicy(Record):
    policy_id: str
    rules: dict[str, AccessRule]
    order_owners: dict[str, str]


class Observation(Record):
    observation_id: str
    operation_id: str
    method: Literal["GET"] = "GET"
    path: str
    identity: Literal["anonymous", "user_a", "user_b", "admin"]
    status_code: int = Field(ge=100, le=599)
    body: dict | list


class CheckResult(Record):
    check_id: str
    outcome: Literal["pass", "fail", "inconclusive"]
    expected: str
    observed: str
    evidence_ids: list[str] = Field(min_length=1)


class DemoResult(Record):
    mode: Literal["corrected", "vulnerable"]
    policy_id: str
    inventory: ApiInventory
    observations: list[Observation]
    checks: list[CheckResult]
    limitations: list[str]

    @model_validator(mode="after")
    def verify_evidence(self):
        ids = [item.observation_id for item in self.observations]
        if len(ids) != len(set(ids)):
            raise ValueError("Observation IDs must be unique")
        if any(ref not in ids for check in self.checks for ref in check.evidence_ids):
            raise ValueError("Check refers to missing evidence")
        return self
