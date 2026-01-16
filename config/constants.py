"""Application constants."""

# Agent roles and markers
COSMOS_QUERY_MARKER = "COSMOS_QUERY:"
SQL_QUERY_MARKER = "SQL_QUERY:"
APPROVED_MARKER = "APPROVED:"
REJECT_MARKER = "REJECT:"

# Sync statuses
SYNC_STATUS_SUCCESS = "success"
SYNC_STATUS_FAILED = "failed"
SYNC_STATUS_ALREADY_SYNCHRONIZED = "already_synchronized"
SYNC_STATUS_NO_SYNC = "no_sync"

# SQL validation patterns
DANGEROUS_SQL_PATTERNS = [
    "DROP TABLE",
    "DROP DATABASE",
    "DELETE FROM",
    "UPDATE",
    "TRUNCATE",
]

# Safe SQL operations
SAFE_SQL_OPERATIONS = ["SELECT"]

# Cosmos DB system fields (to be filtered in display)
COSMOS_SYSTEM_FIELDS = ["_rid", "_self", "_etag", "_attachments", "_ts"]

# UI Constants
APP_TITLE = "DB Sync Agent"
APP_ICON = "🔄"
PAGE_LAYOUT = "wide"

# Agent names
AGENT_ANALYZER = "Analyzer"
AGENT_DBSYNC = "DBSync"
AGENT_OPTIMIZER = "Optimizer"
AGENT_REVIEWER = "Reviewer"
AGENT_EXECUTOR = "Executor"
