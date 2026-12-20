"""Consignees model."""

from pydantic import BaseModel


class ConsigneeBase(BaseModel):
    kd_consig: str
    name: str
    address: str
    telp: str
    fax: str


class Consignees(ConsigneeBase):
    pass
