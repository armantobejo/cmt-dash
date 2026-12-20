"""UnifiedShipment model — full detail with OP headers and items."""

from typing import Any

from pydantic import BaseModel


class UnifiedShipmentBase(BaseModel):
    unif_id: str
    shipper_code: str
    shipper_name: str
    consignee_code: str
    consignee_name: str
    agent_code: str
    agent_name: str
    vessel_code: str
    vessel_name: str
    invoice_no: str
    op_header: dict[str, Any]
    op_items: list[dict[str, Any]]


class UnifiedShipment(UnifiedShipmentBase):
    where: str
    notes: str
