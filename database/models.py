CREATE_TASKS_TABLE = (
    "CREATE TABLE IF NOT EXISTS tasks ("
    "id INTEGER PRIMARY KEY AUTOINCREMENT,"
    "title TEXT NOT NULL,"
    "description TEXT,"
    "assigned_to TEXT NOT NULL,"
    "assigned_user_id INTEGER,"
    "deadline TEXT NOT NULL,"
    "status TEXT DEFAULT 'active',"
    "created_by TEXT NOT NULL,"
    "group_message_id INTEGER,"
    "created_at TEXT DEFAULT (datetime('now')),"
    "notified_1day INTEGER DEFAULT 0"
    ")"
)

CREATE_SETTINGS_TABLE = (
    "CREATE TABLE IF NOT EXISTS bot_settings ("
    "key TEXT PRIMARY KEY,"
    "value TEXT NOT NULL"
    ")"
)

CREATE_WORKERS_TABLE = (
    "CREATE TABLE IF NOT EXISTS workers ("
    "user_id INTEGER PRIMARY KEY,"
    "full_name TEXT NOT NULL,"
    "username TEXT"
    ")"
)