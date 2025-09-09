# utils/check_subscription.py

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from bot_config import CHANNEL_USERNAME


async def is_user_subscribed(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=f"@{CHANNEL_USERNAME}", user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except TelegramAPIError as e:
        print(f"Ошибка при проверке подписки: {e}")
        return False