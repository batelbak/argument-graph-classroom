"""Request models (Pydantic, unknown fields rejected; tech.md)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RegisterIn(Strict):
    display_name: Annotated[str, Field(min_length=1, max_length=50)]
    email: Annotated[str, Field(max_length=254, pattern=EMAIL)]
    password: Annotated[str, Field(min_length=8, max_length=128)]
    role: Literal["FACILITATOR", "PARTICIPANT"]
    privacy_accepted: bool

    @field_validator("privacy_accepted")
    @classmethod
    def _accepted(cls, v: bool) -> bool:
        if v is not True:
            raise ValueError("the privacy notice must be accepted")
        return v


class LoginIn(Strict):
    email: Annotated[str, Field(min_length=1, max_length=254)]
    password: Annotated[str, Field(min_length=1, max_length=128)]


class DebateIn(Strict):
    title: Annotated[str, Field(min_length=1, max_length=100)]
    claim: Annotated[str, Field(min_length=1, max_length=500)]


class MemberIn(Strict):
    email: Annotated[str, Field(min_length=1, max_length=254)]
    side: Literal["PRO", "CON"]


class ArgumentIn(Strict):
    text: Annotated[str, Field(min_length=1, max_length=500)]
    target_id: Annotated[int, Field(gt=0, strict=True)]
    relation: Literal["SUPPORT", "ATTACK"]


class ArgumentEditIn(Strict):
    text: Annotated[str, Field(min_length=1, max_length=500)]


class WeightIn(Strict):
    # Strict: the string "0.5" and true are rejected; NaN and infinity too (REQ-ARG-12).
    weight: Annotated[float, Field(ge=0, le=1, strict=True, allow_inf_nan=False)]
