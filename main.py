import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from services.wallet import init_db

from handlers import start, shop, checkout, orders, support, wallet

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

async def main():
    # راه‌اندازی دیتابیس کیف پول
    await init_db()
    
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    
    dp.include_router(start.router)
    dp.include_router(support.router)
    dp.include_router(wallet.router)
    dp.include_router(checkout.router)
    dp.include_router(shop.router)
    dp.include_router(orders.router)
    
    logging.info("🤖 ربات آریاکس در حال اجراست...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())