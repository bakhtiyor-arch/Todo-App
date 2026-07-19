from aiogram import Router, Bot
from aiogram.filters import Command
from aiogram.types import Message
from database.db import set_setting, get_setting
from config import config


router = Router()

TASKS_THREAD_NAME = "Topshiriqlar"
DONE_THREAD_NAME = "Bajarilganlar"


async def is_admin(bot: Bot, user_id: int) -> bool:
    group_id = int(config.group_id.get_secret_value())
    admins = await  bot.get_chat_administrators(group_id)
    return any(admin.user.id == user_id for admin in admins)

async def find_or_create_threads(bot: Bot):
    group_id = int(config.group_id.get_secret_value())

    tasks_thread_id = await get_setting("tasks_thread_id")
    done_thread_id = await get_setting("done_thread_id")

    if tasks_thread_id and done_thread_id:
        return int(tasks_thread_id), int(done_thread_id)

    if not tasks_thread_id:
        tasks_forum = await bot.create_forum_topic(
            chat_id=group_id,
            name = TASKS_THREAD_NAME
        )
        await set_setting("tasks_thread_id", str(tasks_forum.message_thread_id))
        tasks_thread_id = tasks_forum.message_thread_id

    if not done_thread_id:
        done_forum = await bot.create_forum_topic(
            chat_id=group_id,
            name = DONE_THREAD_NAME
        )
        await set_setting("done_thread_id", str(done_forum.message_thread_id))
        done_thread_id = done_forum.message_thread_id
    return int(tasks_thread_id), int(done_thread_id)

@router.message(Command("setup"))
async def cmd_setup(message: Message):  # bot parametri yo'q!
    if not await is_admin(message.bot, message.from_user.id):
        await message.answer("❌ Bu komanda faqat adminlar uchun!")
        return

    await message.answer("⚙️ Sozlanmoqda...")
    tasks_id, done_id = await find_or_create_threads(message.bot)

    await message.answer(
        f"✅ Muvaffaqiyatli sozlandi!\n\n"
        f"📋 Topshiriqlar thread: <code>{tasks_id}</code>\n"
        f"✅ Bajarilganlar thread: <code>{done_id}</code>"
    )


