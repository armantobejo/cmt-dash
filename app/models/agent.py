"""Agent model."""

from pydantic import BaseModel


class AgentBase(BaseModel):
    agent_code: str
    code: str
    name: str
    address: str
    telp: str
    fax: str
    pic: str
    kd_account: str
    acct_cr: str


class Agent(AgentBase):
    pass
