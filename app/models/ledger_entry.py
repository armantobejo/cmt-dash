"""Ledger entry model — fillable fields only."""

from datetime import date

from pydantic import BaseModel


class LedgerEntryBase(BaseModel):
    account_code: str
    debit: float
    credit: float
    reference: str
    transaction_date: date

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
