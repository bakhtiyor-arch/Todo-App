import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from database.db import get_tasks_for_notification, mark_notified


async def check_deadlines(bot):
    tasks = await get_tasks_for_notification()

    for task in tasks:
        task_id, title, assigned_user_id, deadline = task

        try:
            await bot.send_message(
                chat_id=assigned_user_id,
                text=(
                    f"⚠️ <b>Deadline eslatmasi!</b>\n\n"
                    f"📌 <b>{title}</b>\n"
                    f"⏰ Deadline: <b>{deadline}</b>\n\n"
                    f"Deadline tugashiga 1 kun qoldi!\n"
                    f"📊 /mytasks — topshiriqni ko'rish"
                )
            )
            await mark_notified(task_id)
        except Exception as e:
            logging.error(f"Notification yuborishda xato #{task_id}: {e}")


def setup_scheduler(bot):
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        check_deadlines,
        trigger="cron",
        hour=16,
        minute=5,
        args=[bot]
    )
    scheduler.start()
    return scheduler


























