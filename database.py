import aiosqlite

DB_NAME = "reminders.db"

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                remind_at TEXT NOT NULL,
                sent INTEGER DEFAULT 0
            )
        """)
        await db.commit()

async def add_reminder(user_id: int, text: str, remind_at: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO reminders (user_id, text, remind_at) VALUES (?, ?, ?)",
            (user_id, text, remind_at)
        )
        await db.commit()

async def get_pending_reminders(now: str):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
            "SELECT id, user_id, text FROM reminders WHERE sent = 0 AND remind_at <= ?",
            (now,)
        ) as cursor:
            return await cursor.fetchall()

async def mark_sent(reminder_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("UPDATE reminders SET sent = 1 WHERE id = ?", (reminder_id,))
        await db.commit()
        