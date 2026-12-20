"""Table-name constants for second-layer DBF tables.

MANIFEST is a Q-11 Tier A ingest candidate (not in the 18-table sync by
default). queries.py uses MANIFEST_TABLE so the SQL identifier is declared
here, not hardcoded at each call site; MANIFEST_DEPENDENCY names the blocking
decision shown in the UI while ingest is pending.
"""
MANIFEST_TABLE = "MANIFEST"
MANIFEST_DEPENDENCY = "MANIFEST ingest (second-layer DBF, see docs/decisions/q11-second-layer-ingest-brief.md)"
