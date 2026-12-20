"""Pydantic models mirroring Laravel Eloquent User / CmtQueries tables."""

from datetime import datetime

from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Core user
# ---------------------------------------------------------------------------

class UserInDB(BaseModel):
    """Laravel `users` table — mass-assignable fields only."""
    id: int
    username: str
    display_name: str = ""
    role: str  # superadmin/admin/management/staff/customer
    authenticated: bool = False
    customer_company: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def level(self) -> int:
        return {"superadmin": 5, "admin": 4, "management": 3,
                "staff": 2, "customer": 1}.get(self.role, 0)


# ---------------------------------------------------------------------------
# Session cookie value → user lookup
# ---------------------------------------------------------------------------

class SessionToken(BaseModel):
    token: str

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Ledger entry
# ---------------------------------------------------------------------------

class LedgerEntryBase(BaseModel):
    account_code: str
    debit: float
    credit: float
    reference: str
    transaction_date: datetime

    class Config:
        from_attributes = True


class LedgerEntry(LedgerEntryBase):
    rowid_: int
    no_invoice: bool
    ref_shittmen: str
    ei: str
    date_of_issue: str
    shipper_code: str
    customer: str
    grand_usd: float
    grand_rp: float
    byr_usd: float
    byr_rp: float
    selisih_us: float
    selisih_id: str
    lunas: str
    remark: str


# ---------------------------------------------------------------------------
# Invoice
# ---------------------------------------------------------------------------

class InvoiceBase(BaseModel):
    k_invoice: str
    no_invoice: str | None = None
    ei: str
    refshittmen: str
    date_of_issue: str
    shipper_code: str
    customer: str
    grand_usd: float
    grand_rp: float
    byr_usd: float
    byr_rp: float
    selisih_us: float
    selisih_id: str
    lunas: str
    note: str
    blno: str
    blno3: str
    vessel_name: str
    etddate: str
    etadate: str
    customer_name: str
    vendor: str
    jenciskost: str
    description: str
    currency: str
    qty: int
    selling: str
    jumlah: str
    nota_stauan_name: str
    kd_satuan: str


class Invoice(InvoiceBase):
    header: dict
    line_items: list


# ---------------------------------------------------------------------------
# Unified Shipment
# ---------------------------------------------------------------------------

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
    op_header: dict
    op_items: list


class UnifiedShipment(UnifiedShipmentBase):
    where: str
    notes: str


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Shippers
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Consignees
# ---------------------------------------------------------------------------

class ConsigneeBase(BaseModel):
    kd_consig: str
    name: str
    address: str
    telp: str
    fax: str


class Consignees(ConsigneeBase):
    pass


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------

class AccountBase(BaseModel):
    kd_account: str
    nm_account: str
    sld_normal: str
    type: str
    group: str
    active: bool


class Account(AccountBase):
    pass


# ---------------------------------------------------------------------------
# Top customers (non-customer roles excluded)
# ---------------------------------------------------------------------------

class TopCustomerBase(BaseModel):
    unissued_count: int
    issued_count: int
    total_unpaid: int


class TopCustomers(BaseModel):
    pass
