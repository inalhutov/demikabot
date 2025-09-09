# main.py

import asyncio
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from bot_config import BOT_TOKEN
from handlers import router
from database import create_all_tables


async def on_startup(bot: Bot):
    from aiogram.types import BotCommand
    await bot.set_my_commands([
        BotCommand(command='start', description='⭐️Запуск / перезапуск'),
    ])


async def main():
    # Создание таблиц, если их ещё нет
    create_all_tables()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    dp.include_router(router)

    print("Бот запущен...")
    await on_startup(bot)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
