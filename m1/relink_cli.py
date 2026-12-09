"""Pinned-engine relink compatibility: recognize SQLite ANALYZE statistics.

No pipeline/table writes here. All preview, identity, schema and transaction
checks remain in the upstream command. Unknown columns/tables still fail.
"""
import sys
from db import relink

relink._AUXILIARY_COLUMNS['sqlite_stat1'] = {'tbl', 'idx', 'stat'}

if __name__ == '__main__':
    relink.main([arg for arg in sys.argv[1:] if arg != '--relink-photos'])
