"""Shippers model."""

from pydantic import BaseModel


class ShipperBase(BaseModel):
    kd_shipper: str
    kd_bu: str
    name: str
    address: str
    telp: str
    fax: str
    kd_jnscust: str
    term: str
    npwp: str
    npwp_address: str


class Shippers(ShipperBase):
    pass
