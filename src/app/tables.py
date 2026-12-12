"""Single source of truth for DBF source-table names referenced by UI sections.

Table identifiers must live here, not inline in queries/templates, so a rename
or a promotion from pending-ingest lands in exactly one place.
"""

# Section -> source table (parent, child) as declared in docs/data-provenance.md.
SHIPMENT_DETAIL_SECTIONS = {
    "manifest": {"table": "MANIFEST", "child": None},
    "operational_cost": {"table": "OPRCOST", "child": "OPRCOST_R"},
    "invoice": {"table": "INVOICE", "child": "INVOICE_R"},
    "drcn": {"table": "DRCRFULL", "child": "DRCRFULL_R"},
}

MANIFEST_TABLE = "MANIFEST"
MANIFEST_DEPENDENCY = "MANIFEST ingest (second-layer DBF, see docs/decisions/q11-second-layer-ingest-brief.md)"
