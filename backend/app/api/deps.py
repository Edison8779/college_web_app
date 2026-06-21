from app.db.session import get_db as _get_db

# Re-export for route dependencies
get_db = _get_db
