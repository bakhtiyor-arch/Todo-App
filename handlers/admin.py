from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from datetime import datetime
from states.task_states import AdminTaskForm
from database.db import add_task, get_setting, update_task_message_id, get_all_workers, get_worker_by_id
from handlers.setup import is_admin

router = Router()

def format_task_message(task_id: int, title: str, description: str,
                         assigned_to: str, assigned_username: str | None,
                         deadline: str, created_by: str) -> str:
    username_line = f"🔗 <b>Username:</b> @{assigned_username}" if assigned_username else ""
    return (
        f"📋 <b>Yangi topshiriq #{task_id}</b>\n\n"
        f"📌 <b>Topshiriq:</b> {title}\n"
        f"📝 <b>Izoh:</b> {description}\n"
        f"👤 <b>Bajaruvchi:</b> {assigned_to}\n"
        f"{username_line}\n"
        f"⏰ <b>Deadline:</b> {deadline}\n"
        f"👨‍💼 <b>Qo'shgan:</b> {created_by}\n\n"
        f"🔄 <b>Status:</b> Jarayonda"
    )

async def show_workers_keyboard(message: Message):
    workers = await get_all_workers()

    if not workers:
        await message.answer(
            "❌ Hali hech kim ro'yxatda yo'q!\n"
            "Ishchilar botga /start bosib ro'yxatdan o'tishi kerak."
        )
        return False

    buttons = []
    for i, (user_id, full_name, username) in enumerate(workers, start=1):
        uname = f"@{username}" if username else "username yo'q"
        buttons.append([
            InlineKeyboardButton(
                text=f"{i}. {full_name} ({uname})",
                callback_data=f"assign_{user_id}"
            )
        ])

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("3️⃣ Bajaruvchini tanlang:", reply_markup=keyboard)
    return True

@router.message(Command("newtask"))
async def cmd_new_task(message: Message, state: FSMContext):
    if not await is_admin(message.bot, message.from_user.id):
        await message.answer("❌ Bu komanda faqat adminlar uchun!")
        return

    await state.set_state(AdminTaskForm.title)
    await message.answer(
        "📋 <b>Yangi topshiriq qo'shish</b>\n\n"
        "1️⃣ Topshiriq nomini kiriting:\n\n"
        "/cancel — bekor qilish"
    )

@router.message(AdminTaskForm.title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(AdminTaskForm.description)
    await message.answer("2️⃣ Izoh kiriting:")

@router.message(AdminTaskForm.description)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(AdminTaskForm.assigned_to)
    result = await show_workers_keyboard(message)
    if not result:
        await state.clear()

@router.callback_query(F.data.startswith("assign_"))
async def process_assign_worker(callback: CallbackQuery, state: FSMContext):
    current_state = await state.get_state()
    if current_state != AdminTaskForm.assigned_to:
        await callback.answer()
        return

    worker_id = int(callback.data.split("_")[1])
    worker = await get_worker_by_id(worker_id)
    if not worker:
        await callback.answer("❌ Ishchi topilmadi!")
        return

    user_id, full_name, username = worker
    display = f"{full_name} (@{username})" if username else full_name

    await state.update_data(
        assigned_to=full_name,
        assigned_user_id=user_id,
        assigned_username=username
    )
    await state.set_state(AdminTaskForm.deadline)

    await callback.message.edit_text(f"✅ Bajaruvchi: <b>{display}</b>")
    await callback.message.answer(
        "4️⃣ Deadline kiriting:\n"
        "📅 Format: <code>DD.MM.YYYY</code>\n"
        "Masalan: <code>25.12.2025</code>"
    )
    await callback.answer()

@router.message(AdminTaskForm.deadline)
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

    created_by = message.from_user.full_name
    assigned_username = data.get("assigned_username")

    task_id = await add_task(
        title=data["title"],
        description=data["description"],
        assigned_to=data["assigned_to"],
        assigned_user_id=data.get("assigned_user_id"),
        deadline=deadline_str,
        created_by=created_by,
    )

    tasks_thread_id = await get_setting("tasks_thread_id")
    from config import config
    group_id = int(config.group_id.get_secret_value())

    text = format_task_message(
        task_id, data["title"], data["description"],
        data["assigned_to"], assigned_username, deadline_str, created_by
    )

    if tasks_thread_id:
        group_msg = await message.bot.send_message(
            chat_id=group_id,
            message_thread_id=int(tasks_thread_id),
            text=text
        )
        await update_task_message_id(task_id, group_msg.message_id)

    # Ishchiga notification
    if data.get("assigned_user_id"):
        try:
            await message.bot.send_message(
                chat_id=data["assigned_user_id"],
                text=(
                    f"📋 <b>Sizga yangi topshiriq yuklatildi!</b>\n\n"
                    f"📌 <b>{data['title']}</b>\n"
                    f"📝 {data['description']}\n"
                    f"⏰ Deadline: <b>{deadline_str}</b>\n"
                    f"👨‍💼 Bergan: {created_by}\n\n"
                    f"📊 /mytasks — topshiriqlarimni ko'rish"
                )
            )
        except Exception:
            pass

    await message.answer(
        f"✅ Topshiriq #{task_id} muvaffaqiyatli qo'shildi!\n"
        f"📋 <b>{data['title']}</b> → {data['assigned_to']}"
    )
