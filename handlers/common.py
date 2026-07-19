from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from database.db import add_worker, get_worker_by_id
from states.task_states import RegisterForm
from handlers.setup import is_admin

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    # Admin tekshirish
    if await is_admin(message.bot, message.from_user.id):
        await message.answer(
            f"👋 Salom, Admin {message.from_user.full_name}!\n\n"
            f"📋 /newtask — yangi topshiriq qo'shish\n"
            f"⚙️ /setup — bot sozlamasi"
        )
        return

    # Ishchi avval ro'yxatdan o'tganmi?
    existing = await get_worker_by_id(message.from_user.id)
    if existing:
        await message.answer(
            f"👋 Salom, {existing[1]}!\n\n"
            f"📋 /mytask — o'zingizga topshiriq qo'shish\n"
            f"📊 /mytasks — mening topshiriqlarim"
        )
        return

    await state.set_state(RegisterForm.full_name)
    await message.answer(
        "👋 Xush kelibsiz!\n\n"
        "Ismingizni kiriting (masalan: Abdullayev Jahongir):"
    )

@router.message(RegisterForm.full_name)
async def process_full_name(message: Message, state: FSMContext):
    full_name = message.text.strip()
    if len(full_name) < 2:
        await message.answer("❌ Ism juda qisqa! Qayta kiriting:")
        return

    await add_worker(
        user_id=message.from_user.id,
        full_name=full_name,
        username=message.from_user.username
    )
    await state.clear()

    await message.answer(
        f"✅ Ro'yxatdan o'tdingiz!\n\n"
        f"👤 Ism: <b>{full_name}</b>\n"
        f"🔗 Username: @{message.from_user.username or "yo'q"}\n\n"
        f"📋 /mytask — o'zingizga topshiriq qo'shish"
    )

@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("❌ Bekor qilindi.")
