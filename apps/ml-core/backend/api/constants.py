"""
Shared API constants. Query param names and allowed values align with frontend
(src/lib/constants.ts and archive filter usage) for consistency.
"""

# Archive list endpoint query params (GET /archive/matches)
ARCHIVE_QUERY_STYLE = "style"
ARCHIVE_QUERY_PRESSING = "pressing"
ARCHIVE_QUERY_FORMATION = "formation"
ARCHIVE_QUERY_COMPETITION = "competition"

# Common pressing intensity values (Simple Stats, Archive)
PRESSING_LEVELS = ("Low", "Medium", "High")
