"""Invoice model — primary invoice fields."""


from pydantic import BaseModel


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
