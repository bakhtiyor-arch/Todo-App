import aiosqlite
from datetime import datetime, timedelta

from database.models import CREATE_TASKS_TABLE, CREATE_SETTINGS_TABLE, CREATE_WORKERS_TABLE


DB_PATH = "todo_bot.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(CREATE_TASKS_TABLE)
        await db.execute(CREATE_SETTINGS_TABLE)
        await db.execute(CREATE_WORKERS_TABLE)
        await db.commit()

async def get_setting(key: str) -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT value FROM bot_settings WHERE key=?", (key,),
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None

async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO bot_settings (key, value) VALUES (?, ?)",
            (key, value)
        )
        await db.commit()


async def add_task(
        title: str,
        description: str,
        assigned_to: str,
        assigned_user_id: int | None,
        deadline: str,
        created_by: str,
        group_message_id: int | None = None

) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO tasks
            (title, description, assigned_to, assigned_user_id, deadline, created_by, group_message_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (title, description, assigned_to, assigned_user_id, deadline, created_by, group_message_id)
        )
        await db.commit()
        return cursor.lastrowid

async def update_task_message_id(task_id: int, message_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE tasks SET group_message_id = ? WHERE id = ?",
            (message_id, task_id)
        )
        await db.commit()



async def get_worker_by_id(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, full_name, username FROM workers WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            return await cursor.fetchone()

async def add_worker(user_id: int, full_name: str, username: str | None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO workers (user_id, full_name, username) VALUES (?, ?, ?)",
            (user_id, full_name, username),
        )
        await db.commit()

async def get_all_workers() -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, full_name, username FROM workers ORDER BY full_name"
        ) as cursor:
            return await cursor.fetchall()


async def get_task_by_id(task_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)  # {} emas, () bo'lishi kerak!
        ) as cursor:
            return await cursor.fetchone()

async def update_task_status(task_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE tasks SET status = ? WHERE id = ?",
            (status, task_id)
        )
        await db.commit()

async def update_task_deadline(task_id: int, deadline: str, comment: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        if comment:
            await db.execute(
                "UPDATE tasks SET deadline = ?, description = ?, status = 'active' WHERE id = ?",
                (deadline, comment, task_id)
            )
        else:
            await db.execute(
                "UPDATE tasks SET deadline = ?, status = 'active' WHERE id = ?",
                (deadline, task_id)
            )
        await db.commit()

async def get_active_tasks_by_user(user_id: int) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, title, deadline, status FROM tasks WHERE assigned_user_id = ? AND status != 'done' ",
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()

async def get_all_tasks_by_user(user_id: int) -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """SELECT id, title, deadline, status 
            FROM tasks 
            WHERE assigned_user_id = ?
            ORDER BY created_at DESC""",
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()

# async def get_tasks_for_notification() -> list:
#     """Deadline 1 kun qolgan, hali xabar yuborilmagan topshiriqlar"""
#     tomorrow = (datetime.now() + timedelta(days=1)).strftime("%d.%m.%Y")
#     async with aiosqlite.connect(DB_PATH) as db:
#         async with db.execute(
#             """SELECT id, title, assigned_user_id, deadline
#             FROM tasks
#             WHERE deadline = ?
#             AND status = 'active'
#             AND notified_1day = 0
#             AND assigned_user_id IS NOT NULL""",
#             (tomorrow,)
#         ) as cursor:
#             return await cursor.fetchall()

async def get_tasks_for_notification() -> list:
    """Barcha active topshiriqlar uchun har kuni notification"""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """SELECT id, title, assigned_user_id, deadline 
            FROM tasks 
            WHERE status = 'active'
            AND assigned_user_id IS NOT NULL"""
        ) as cursor:
            return await cursor.fetchall()

async def mark_notified(task_id: int):
    """Xabar yuborilganini belgilaymiz"""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE tasks SET notified_1day = 1 WHERE id = ?",
            (task_id,)
        )
        await db.commit()


async def get_all_tasks() -> list:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC"
        ) as cursor:
            return await cursor.fetchall()

















