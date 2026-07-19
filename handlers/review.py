from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from datetime import datetime
from states.task_states import ReviewForm
from database.db import (
    get_task_by_id, update_task_status, update_task_deadline,
    get_all_tasks_by_user, get_setting
)
from handlers.setup import is_admin

router = Router()

@router.message(Command("mytasks"))
async def cmd_my_tasks(message: Message):
    tasks = await get_all_tasks_by_user(message.from_user.id)

    if not tasks:
        await message.answer("📭 Sizda faol topshiriqlar yo'q.")
        return

    buttons = []
    for task_id, title, deadline, status in tasks:
        status_icon = "🔄" if status == "active" else "👀"
        buttons.append([
            InlineKeyboardButton(
                text=f"{status_icon} #{task_id} — {title} | {deadline}",
                callback_data=f"task_detail_{task_id}"
            )
        ])

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await message.answer("📋 <b>Sizning topshiriqlaringiz:</b>", reply_markup=keyboard)

@router.callback_query(F.data.startswith("task_detail_"))
async def show_task_detail(callback: CallbackQuery):
    task_id = int(callback.data.split("_")[2])
    task = await get_task_by_id(task_id)

    if not task:
        await callback.answer("❌ Topshiriq topilmadi!")
        return

    t_id, title, desc, assigned_to, assigned_user_id, deadline, status, created_by, *_ = task

    if assigned_user_id != callback.from_user.id:
        await callback.answer("❌ Bu sizning topshiriqingiz emas!")
        return

    status_text = {
        "active": "🔄 Jarayonda",
        "review": "👀 Tekshiruvda",
        "done": "✅ Bajarilgan"
    }.get(status, status)

    text = (
        f"📋 <b>Topshiriq #{t_id}</b>\n\n"
        f"📌 <b>Topshiriq:</b> {title}\n"
        f"📝 <b>Izoh:</b> {desc}\n"
        f"⏰ <b>Deadline:</b> {deadline}\n"
        f"👨‍💼 <b>Bergan:</b> {created_by}\n"
        f"🔄 <b>Status:</b> {status_text}"
    )

    buttons = []
    if status == "active":
        buttons.append([
            InlineKeyboardButton(
                text="📤 Review ga yuborish",
                callback_data=f"send_review_{t_id}"
            )
        ])

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons) if buttons else None
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("send_review_"))
async def send_to_review(callback: CallbackQuery):
    task_id = int(callback.data.split("_")[2])
    task = await get_task_by_id(task_id)

    if not task:
        await callback.answer("❌ Topshiriq topilmadi!")
        return

    t_id, title, desc, assigned_to, assigned_user_id, deadline, status, created_by, *_ = task

    if assigned_user_id != callback.from_user.id:
        await callback.answer("❌ Bu sizning topshiriqingiz emas!")
        return

    if status != "active":
        await callback.answer("❌ Bu topshiriq allaqachon review da!")
        return

    await update_task_status(task_id, "review")

    from config import config
    group_id = int(config.group_id.get_secret_value())
    tasks_thread_id = await get_setting("tasks_thread_id")

    admin_buttons = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Done", callback_data=f"approve_{task_id}"),
            InlineKeyboardButton(text="🔁 Reject", callback_data=f"reject_{task_id}")
        ]
    ])

    await callback.bot.send_message(
        chat_id=group_id,
        message_thread_id=int(tasks_thread_id) if tasks_thread_id else None,
        text=(
            f"👀 <b>Review so'rovi #{task_id}</b>\n\n"
            f"📌 <b>Topshiriq:</b> {title}\n"
            f"📝 <b>Izoh:</b> {desc}\n"
            f"👤 <b>Ishchi:</b> {assigned_to}\n"
            f"⏰ <b>Deadline:</b> {deadline}\n\n"
            f"<b>{assigned_to}</b> ning ishi tayyor, ko'rib chiqing!"
        ),
        reply_markup=admin_buttons
    )

    await callback.message.edit_text(
        f"📤 <b>Topshiriq #{task_id} review ga yuborildi!</b>\n"
        f"Admin tekshirib javob beradi."
    )
    await callback.answer("✅ Yuborildi!")

@router.callback_query(F.data.startswith("approve_"))
async def approve_task(callback: CallbackQuery):
    if not await is_admin(callback.bot, callback.from_user.id):
        await callback.answer("❌ Faqat adminlar uchun!")
        return

    task_id = int(callback.data.split("_")[1])
    task = await get_task_by_id(task_id)

    if not task:
        await callback.answer("❌ Topshiriq topilmadi!")
        return

    t_id, title, desc, assigned_to, assigned_user_id, deadline, status, created_by, *_ = task

    if status == "done":
        await callback.answer("❌ Allaqachon bajarilgan!")
        return

    await update_task_status(task_id, "done")

    from config import config
    group_id = int(config.group_id.get_secret_value())
    done_thread_id = await get_setting("done_thread_id")

    # Debug uchun
    print(f"DEBUG: done_thread_id = {done_thread_id}, type = {type(done_thread_id)}")

    await callback.bot.send_message(
        chat_id=group_id,
        message_thread_id=int(done_thread_id),
        text=(
            f"✅ <b>Bajarildi #{task_id}</b>\n\n"
            f"📌 <b>Topshiriq:</b> {title}\n"
            f"📝 <b>Izoh:</b> {desc}\n"
            f"👤 <b>Bajaruvchi:</b> {assigned_to}\n"
            f"⏰ <b>Deadline:</b> {deadline}"
        )
    )

    if assigned_user_id:
        try:
            await callback.bot.send_message(
                chat_id=assigned_user_id,
                text=(
                    f"🎉 <b>Topshiriq #{task_id} tasdiqlandi!</b>\n\n"
                    f"📌 <b>{title}</b>\n\n"
                    f"Zo'r ish!"
                )
            )
        except Exception:
            pass

    await callback.message.edit_text(
        callback.message.text + "\n\n✅ <b>TASDIQLANDI</b>",
        reply_markup=None
    )
    await callback.answer("✅ Tasdiqlandi!")

@router.callback_query(F.data.startswith("reject_"))
async def reject_task(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.bot, callback.from_user.id):
        await callback.answer("❌ Faqat adminlar uchun!")
        return

    task_id = int(callback.data.split("_")[1])
    task = await get_task_by_id(task_id)

    if not task:
        await callback.answer("❌ Topshiriq topilmadi!")
        return

    # Guruhda xabarni yangilaymiz
    await callback.message.edit_text(
        callback.message.text + "\n\n🔁 <b>QAYTA ISHLASH KERAK</b>",
        reply_markup=None
    )

    # MUHIM: state ni adminning PRIVATE chati uchun o'rnatamiz
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.storage.base import StorageKey

    private_state = FSMContext(
        storage=state.storage,
        key=StorageKey(
            bot_id=callback.bot.id,
            chat_id=callback.from_user.id,   # private chat id
            user_id=callback.from_user.id
        )
    )

    await private_state.update_data(reject_task_id=task_id)
    await private_state.set_state(ReviewForm.new_deadline)

    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text=(
            f"🔁 <b>Topshiriq #{task_id} qayta ishlash</b>\n\n"
            f"Yangi deadline kiriting:\n"
            f"📅 Format: <code>DD.MM.YYYY</code>"
        )
    )
    await callback.answer()

@router.message(ReviewForm.new_deadline, F.chat.type == "private")
async def process_new_deadline(message: Message, state: FSMContext):
    try:
        deadline = datetime.strptime(message.text.strip(), "%d.%m.%Y")
        if deadline.date() < datetime.now().date():
            await message.answer("❌ O'tgan sana bo'lishi mumkin emas! Qayta kiriting:")
            return
        deadline_str = deadline.strftime("%d.%m.%Y")
    except ValueError:
        await message.answer("❌ Noto'g'ri format!\nMasalan: <code>25.12.2025</code>")
        return

    await state.update_data(new_deadline=deadline_str)
    await state.set_state(ReviewForm.new_comment)
    await message.answer("✏️ Yangi izoh kiriting (nima o'zgartirish kerak):")

@router.message(ReviewForm.new_comment, F.chat.type == "private")
async def process_new_comment(message: Message, state: FSMContext):
    data = await state.get_data()
    task_id = data["reject_task_id"]
    new_deadline = data["new_deadline"]
    new_comment = message.text.strip()
    await state.clear()

    task = await get_task_by_id(task_id)
    t_id, title, desc, assigned_to, assigned_user_id, old_deadline, *_ = task

    await update_task_deadline(task_id, new_deadline, new_comment)

    # Ishchiga xabar
    if assigned_user_id:
        try:
            await message.bot.send_message(
                chat_id=assigned_user_id,
                text=(
                    f"🔁 <b>Topshiriq #{task_id} qayta ishlash kerak!</b>\n\n"
                    f"📌 <b>{title}</b>\n"
                    f"💬 <b>Admin izohi:</b> {new_comment}\n"
                    f"⏰ <b>Yangi deadline:</b> {new_deadline}\n\n"
                    f"📊 /mytasks — topshiriqni ko'rish"
                )
            )
        except Exception:
            pass

    await message.answer(
        f"✅ Topshiriq #{task_id} qaytarildi.\n"
        f"💬 Izoh: {new_comment}\n"
        f"⏰ Yangi deadline: <b>{new_deadline}</b>"
    )

