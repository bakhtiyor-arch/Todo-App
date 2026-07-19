from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from datetime import datetime
from states.task_states import WorkerTaskForm
from database.db import add_task, get_setting, update_task_message_id
from handlers.admin import format_task_message

router = Router()

@router.message(Command("mytask"))
async def cmd_my_task(message: Message, state: FSMContext):
    await state.set_state(WorkerTaskForm.title)
    await message.answer(
        "📋 <b>O'zingizga topshiriq qo'shish</b>\n\n"
        "1️⃣ Topshiriq nomini kiriting:\n\n"
        "/cancel — bekor qilish"
    )

@router.message(WorkerTaskForm.title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(WorkerTaskForm.description)
    await message.answer("2️⃣ Izoh kiriting:")

@router.message(WorkerTaskForm.description)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(WorkerTaskForm.deadline)
    await message.answer(
        "3️⃣ Deadline kiriting:\n"
        "📅 Format: <code>DD.MM.YYYY</code>\n"
        "Masalan: <code>25.12.2025</code>"
    )

@router.message(WorkerTaskForm.deadline)
async def process_deadline(message: Message, state: FSMContext):
    try:
        deadline = datetime.strptime(message.text.strip(), "%d.%m.%Y")
        if deadline.date() < datetime.now().date():
            await message.answer("❌ Deadline o'tgan sana bo'lishi mumkin emas! Qayta kiriting:")
            return
        deadline_str = deadline.strftime("%d.%m.%Y")
    except ValueError:
        await message.answer("❌ Noto'g'ri format! Qayta kiriting:\nMasalan: <code>25.12.2025</code>")
        return

    data = await state.get_data()
    await state.clear()

    # Ismni Telegram dan olamiz, so'ramaymiz
    worker_name = message.from_user.full_name
    worker_id = message.from_user.id

    task_id = await add_task(
        title=data["title"],
        description=data["description"],
        assigned_to=worker_name,
        assigned_user_id=worker_id,
        deadline=deadline_str,
        created_by=worker_name,
    )

    tasks_thread_id = await get_setting("tasks_thread_id")
    from config import config
    group_id = int(config.group_id.get_secret_value())

    text = format_task_message(
        task_id, data["title"], data["description"],
        worker_name, deadline_str, worker_name
    )

    if tasks_thread_id:
        group_msg = await message.bot.send_message(
            chat_id=group_id,
            message_thread_id=int(tasks_thread_id),
            text=text
        )
        await update_task_message_id(task_id, group_msg.message_id)

    await message.answer(
        f"✅ Topshiriq #{task_id} qo'shildi!\n"
        f"📋 <b>{data['title']}</b>"
    )