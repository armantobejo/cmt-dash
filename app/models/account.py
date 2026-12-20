"""Accounts model."""

from pydantic import BaseModel


class AccountBase(BaseModel):
    kd_account: str
    nm_account: str
    sld_normal: str
    type: str
    group: str
    active: bool


class Account(AccountBase):
    pass
