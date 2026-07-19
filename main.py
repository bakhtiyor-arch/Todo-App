import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from config import config
from database.db import init_db
from handlers import setup, admin, worker, common, review
from scheduler import setup_scheduler

async def main():
    logging.basicConfig(level=logging.INFO)

    bot = Bot(
        token=config.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(common.router)
    dp.include_router(setup.router)
    dp.include_router(admin.router)
    dp.include_router(worker.router)
    dp.include_router(review.router)
    await init_db()
    scheduler = setup_scheduler(bot)

    print("✅ Bot ishga tushdi!")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()

if __name__ == "__main__":
    asyncio.run(main())