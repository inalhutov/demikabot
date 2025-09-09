from aiogram import Router, F, types
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, FSInputFile
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from utils.check_subscription import is_user_subscribed
from bot_config import SOCIAL_LINKS
import smtplib
from email.mime.text import MIMEText
from database import User, session_scope  # Import User model and session_scope (now using SQLite)
from aiogram.enums import ParseMode

router = Router()
MARKDOWN = ParseMode.MARKDOWN


# Состояния для теста на тип кожи, службы заботы и новостей
class SkinTest(StatesGroup):
    question_1 = State()
    question_2 = State()
    question_3 = State()
    question_4 = State()
    question_5 = State()
    result = State()


class SupportStates(StatesGroup):
    waiting_for_question = State()


class NewsStates(StatesGroup):
    waiting_for_news_text = State()
    waiting_for_news_photo = State()


# Кнопки
def subscribe_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подписаться на канал", url="https://t.me/geodemika")],
            [InlineKeyboardButton(text="Я подписался", callback_data="check_subscribe")]
        ]
    )


def main_menu_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📱 Наши соцсети", callback_data="social")],
            [InlineKeyboardButton(text="🤝 Сотрудничество", callback_data="contest")],
            [InlineKeyboardButton(text="🌤 Сезонный гайд", callback_data="guide")],
            [InlineKeyboardButton(text="🧪 Тест на тип кожи", callback_data="test_skin")],
            [InlineKeyboardButton(text="💌 Служба заботы", callback_data="support")],
        ]
    )


def social_media_keyboard():
    platform_emojis = {
        "Instagram": "📸",
        "TikTok": "🎵",
        "ВКонтакте": "🔵",
        "YouTube": "▶️",
        "Telegram": "📬"
    }
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
                            [InlineKeyboardButton(text=f"{platform_emojis[platform]} {platform}", url=url)]
                            for platform, url in SOCIAL_LINKS.items()
                        ] + [[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
    )
    return keyboard


def contest_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Анкета", url="https://forms.gle/DTYSUgs1CtKoC1Vg8")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def guide_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔗 Забрать гайд (GoogleDocs)",
                                  url="https://drive.google.com/file/d/1EUr9B18m5jq1pjcAjHSXlSzLD9ntBIQM/view")],
            [InlineKeyboardButton(text="📄 Получить PDF", callback_data="send_guide_pdf")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def support_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def skin_type_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Сухая кожа", callback_data="skin_dry")],
            [InlineKeyboardButton(text="Нормальная кожа", callback_data="skin_normal")],
            [InlineKeyboardButton(text="Комбинированная кожа", callback_data="skin_combo")],
            [InlineKeyboardButton(text="Жирная кожа", callback_data="skin_oily")],
            [InlineKeyboardButton(text="Чувствительная кожа", callback_data="skin_sensitive")],
            [InlineKeyboardButton(text="Я не уверен/а", callback_data="skin_quiz")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def quiz_question_1_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Сухая и стянутая", callback_data="q1_dry")],
            [InlineKeyboardButton(text="Комфортная и мягкая", callback_data="q1_normal")],
            [InlineKeyboardButton(text="Жирная в Т-зоне, сухая на щеках", callback_data="q1_combo")],
            [InlineKeyboardButton(text="Жирная по всему лицу", callback_data="q1_oily")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def quiz_question_2_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="С strongly сушит, требуется крем сразу", callback_data="q2_dry")],
            [InlineKeyboardButton(text="Чувствуется свежесть, без дискомфорта", callback_data="q2_normal")],
            [InlineKeyboardButton(text="Устраняется блеск, но позже возвращается", callback_data="q2_oily_combo")],
            [InlineKeyboardButton(text="Возникает раздражение или покраснение", callback_data="q2_sensitive")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def quiz_question_3_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Никогда, кожа остаётся матовой", callback_data="q3_dry")],
            [InlineKeyboardButton(text="Лёгкий блеск появляется к вечеру", callback_data="q3_normal")],
            [InlineKeyboardButton(text="Блеск в Т-зоне уже к обеду", callback_data="q3_combo")],
            [InlineKeyboardButton(text="Лоб, нос и подбородок блестят к полудню", callback_data="q3_oily")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def quiz_question_4_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Редко или никогда", callback_data="q4_dry_normal")],
            [InlineKeyboardButton(text="Иногда, особенно в определённые периоды", callback_data="q4_combo")],
            [InlineKeyboardButton(text="Часто, особенно в области лба и носа", callback_data="q4_oily")],
            [InlineKeyboardButton(text="Кожа реагирует почти на всё", callback_data="q4_sensitive")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


def quiz_question_5_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Почти не реагирует", callback_data="q5_normal")],
            [InlineKeyboardButton(text="Иногда немного краснеет", callback_data="q5_combo")],
            [InlineKeyboardButton(text="Часто раздражается и шелушится", callback_data="q5_sensitive_1")],
            [InlineKeyboardButton(text="Появляются высыпания или зуд", callback_data="q5_sensitive_2")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
        ]
    )


# /start
@router.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username
    full_name = message.from_user.full_name

    # Используем session_scope для добавления пользователя (SQLite compatible)
    with session_scope() as session:
        existing_user = session.query(User).filter_by(user_id=user_id).first()
        if not existing_user:
            new_user = User(user_id=user_id, username=username, full_name=full_name, is_admin=False)
            session.add(new_user)
        else:
            # Обновляем данные, если пользователь уже существует
            existing_user.username = username
            existing_user.full_name = full_name

    if await is_user_subscribed(message.bot, user_id):
        photo_otv = FSInputFile("choice.jpeg")  # Assuming the photo is a .jpg file
        await message.answer_photo(
            photo=photo_otv,
            caption="Я расскажу тебе обо всём, что у нас есть интересного. Выбирай, что тебе нравится!",
            reply_markup=main_menu_keyboard()
        )
    else:
        photo = FSInputFile("hello.jpeg")  # Assuming the photo is a .jpg file
        await message.answer_photo(
            photo=photo,
            caption="Привет! Я - Демика, твой персональный помощник в уходе за кожей.\n\n"
                    "Перед началом нашего общения, подпишись на канал Geodemika, "
                    "там ты сможешь участвовать в конкурсе и выиграть набор уходовой косметики на 3 месяца!",
            reply_markup=subscribe_keyboard()
        )


# Проверка после нажатия "Я подписался"
@router.callback_query(F.data == "check_subscribe")
async def check_subscription(callback: CallbackQuery):
    user_id = callback.from_user.id
    if await is_user_subscribed(callback.bot, user_id):
        photo = FSInputFile("choice.jpeg")  # Assuming the photo is a .jpg file
        await callback.message.answer_photo(
            photo=photo,
            caption="Отлично! Теперь ты можешь выбрать, что тебе интересно 👇",
            reply_markup=main_menu_keyboard()
        )
        await callback.message.delete()
    else:
        await callback.answer("Как только подпишешься, возвращайся сюда — я буду ждать!", show_alert=True)


# Обработчик для "Наши соцсети"
@router.callback_query(F.data == "social")
async def handle_social(callback: CallbackQuery):
    message_text = (
        "Выбирай и подписывайся, чтобы оставаться на связи! В каждой соц.сети мы постим разный контент, от экспертного до юмора"
    )
    photo = FSInputFile("social.jpeg")  # Assuming the photo is a .jpg file
    await callback.message.answer_photo(
        photo=photo,
        caption=message_text,
        reply_markup=social_media_keyboard()
    )
    await callback.message.delete()


# Обработчик для "Конкурс"
@router.callback_query(F.data == "contest")
async def handle_contest(callback: CallbackQuery):
    message_text = (
        "Спасибо, что хотите работать с нами! 🫶\n"
        "Чтобы познакомиться поближе, мы подготовили небольшую анкету.\n"
        "Заполните её, пожалуйста, и мы всё изучим!\n"
        "<b>Важный момент 👇</b>\n"
        "К сожалению, из-за новых законов, мы временно не ведём рекламу в Instagram.\n"
        "Но с радостью рассмотрим другие ваши площадки!"
    )

    # photo = FSInputFile("konkurs.jpeg")  # Loading the konkurs photo
    # await callback.message.answer_photo(
    #     photo=photo,
    #     caption=message_text,
    #     reply_markup=contest_keyboard()
    # )

    await callback.message.answer(
        text=message_text,
        reply_markup=contest_keyboard()
    )

    await callback.message.delete()


# Обработчик для "Сезонный гайд"
@router.callback_query(F.data == "guide")
async def handle_guide(callback: CallbackQuery):
    message_text = (
        "Каждый сезон мы составляем гайд! Совместно со специалистами, "
        "я изучаю особенности сезона и подбираю правильный уход, чтобы не навредить коже."
    )
    await callback.message.answer(message_text, reply_markup=guide_keyboard())
    await callback.message.delete()


# Обработчик для отправки PDF
@router.callback_query(F.data == "send_guide_pdf")
async def send_guide_pdf(callback: CallbackQuery):
    # Отправляем сообщение о загрузке
    loading_message = await callback.message.answer("Пожалуйста, подождите, идет загрузка...")

    try:
        pdf_file = FSInputFile("guide.pdf")  # Path to PDF in root directory
        # Заменяем сообщение загрузки на PDF
        await callback.message.bot.edit_message_media(
            chat_id=callback.message.chat.id,
            message_id=loading_message.message_id,
            media=types.InputMediaDocument(media=pdf_file)
        )
        await callback.message.answer(
            "Я отправила тебе PDF-гайд! Если хочешь, можешь вернуться в меню.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад",
                                                       callback_data=f"back_to_menu_with_pdf:{loading_message.message_id}")]]
            )
        )
    except FileNotFoundError:
        await callback.message.bot.edit_message_text(
            chat_id=callback.message.chat.id,
            message_id=loading_message.message_id,
            text="Извини, PDF-гайд временно недоступен. Попробуй получить его через GoogleDocs!"
        )
    except Exception as e:
        print(f"Ошибка при отправке PDF: {e}")
        await callback.message.bot.edit_message_text(
            chat_id=callback.message.chat.id,
            message_id=loading_message.message_id,
            text="Произошла ошибка при отправке PDF. Попробуй позже или используй GoogleDocs!"
        )
    await callback.message.delete()


# Обработчик для "Служба заботы"
@router.callback_query(F.data == "support")
async def handle_support(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SupportStates.waiting_for_question)
    photo = FSInputFile("helphello.jpeg")  # Loading the helphello photo
    sent_message = await callback.message.answer_photo(
        photo=photo,
        caption="Опишите свою проблему в этом чате, отправьте мне и служба заботы свяжется с вами в течение суток😉",
        reply_markup=support_keyboard()
    )
    await state.update_data(prompt_message_id=sent_message.message_id)
    await callback.message.delete()


# Получаем сообщение и отправляем на email
@router.message(SupportStates.waiting_for_question)
async def send_question(message: Message, state: FSMContext):
    user_question = message.text
    user_name = message.from_user.username or message.from_user.full_name
    user_id = message.from_user.id

    await state.update_data(question_message_id=message.message_id)

    # Отправка email
    sender_email = "help@geodemika.ru"
    sender_password = "pb3hgOgYWn1X6R1mtJbo"
    recipient_email = "help@geodemika.ru"

    subject = f"Вопрос от пользователя @{user_name} (ID: {user_id})"
    body = f"Сообщение от пользователя @{user_name} (ID: {user_id}):\n\n{user_question}"

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = recipient_email

    try:
        with smtplib.SMTP_SSL("smtp.mail.ru", 465) as server:
            server.login(sender_email, sender_password)
            server.send_message(msg)
        photo = FSInputFile("After.jpeg")
        sent_response = await message.answer_photo(
            photo=photo,
            caption="Я передала твой вопрос нашей команде заботы. Служба заботы обязательно свяжется с тобой в течение суток",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
            )
        )
        await state.update_data(response_message_id=sent_response.message_id)
    except Exception as e:
        print(f"Ошибка при отправке письма: {e}")
        sent_response = await message.answer(
            "Произошла ошибка при отправке. Попробуйте позже.",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
            )
        )
        await state.update_data(response_message_id=sent_response.message_id)

    await state.clear()


# Обработчик для "Тест на тип кожи"
@router.callback_query(F.data == "test_skin")
async def handle_test_skin(callback: CallbackQuery, state: FSMContext):
    await state.clear()  # Сбрасываем состояние перед началом теста
    await callback.message.answer(
        "Знаешь ли ты свой тип кожи? Выбери вариант или начни тест, если не уверен/а!",
        reply_markup=skin_type_keyboard()
    )
    await callback.message.delete()


# Обработчики для прямого выбора типа кожи
@router.callback_query(F.data == "skin_dry")
async def handle_skin_dry(callback: CallbackQuery):
    photo = FSInputFile("Suh.jpeg")
    await callback.message.answer_photo(
        photo=photo,
        caption="Твоя кожа склонна к сухости — ей не хватает влаги и липидов. \n"
                "Рекомендуется: деликатное очищение, тоники без спирта, средства с гиалуроновой кислотой, масла, сквалан.  \n"
                "Рекомендованный уход с Geodemika: \n"
                "• Очищение: [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) [молочко для снятия макияжа](https://geodemika.ru/r2.php?id=624&com=145231&art=100893345&s=bot_moloko) и [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka)  \n"
                "• Тоник: [Гиалуроновый с витамином C](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
                "• Увлажнение: [Увлажняющий крем с церамидами](https://geodemika.ru/r2.php?id=624&com=145231&art=119983372&s=bot_ceramides) + [Крем-гель для глаз](https://geodemika.ru/r2.php?id=624&com=145231&art=119982851&s=bot_eye) [Anti Age с пептидами (если кожа 30+)](https://geodemika.ru/r2.php?id=624&com=145231&art=119980783&s=bot_antiage)  \n"
                "• Дополнительно: [Праймер для мягкого сияния и защиты от макияжа](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
        ),
        parse_mode=MARKDOWN
    )
    await callback.message.delete()


@router.callback_query(F.data == "skin_normal")
async def handle_skin_normal(callback: CallbackQuery):
    photo = FSInputFile("normal.jpeg")
    await callback.message.answer_photo(
        photo=photo,
        caption="У тебя сбалансированный тип кожи — без выраженной жирности или сухости. ✨\n"
                "Рекомендуется: мягкий уход, избегание кислот, поддержание увлажнения.  \n"
                "Рекомендованный уход с Geodemika: \n"
                "• Очищение: [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka) и [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) + [скраб 2 раза в неделю](https://geodemika.ru/r2.php?id=624&com=145231&art=100897383&s=bot_scrab)  \n"
                "• Тоник: [Гиалуроновый с витамином C](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
                "• Увлажнение: [Anti Age с пептидами (если кожа 30+)](https://geodemika.ru/r2.php?id=624&com=145231&art=119980783&s=bot_antiage) или [Recovery Therapy](https://geodemika.ru/r2.php?id=624&com=145231&art=119980300&s=bot_recovery)  \n"
                "• Дополнительно: [Праймер для гладкости и стойкости макияжа](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)  \n"
                "Примечание: СКРАБ НЕ РЕКОМЕНДУЕТСЯ ДЛЯ ПРОБЛЕМНОЙ КОЖИ С АКТИВНЫМИ ВОСПАЛЕНИЯМИ",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
        ),
        parse_mode=MARKDOWN
    )
    await callback.message.delete()


@router.callback_query(F.data == "skin_combo")
async def handle_skin_combo(callback: CallbackQuery):
    photo = FSInputFile("kombo.jpeg")
    await callback.message.answer_photo(
        photo=photo,
        caption="Классика: жирная Т-зона, сухие щеки. \n"
                "Рекомендуется: разделённый уход — себорегулирующий на Т-зону, увлажняющий на остальное.  \n"
                "Рекомендованный уход с Geodemika: \n"
                "• Очищение: [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) + [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka)  \n"
                "• Тоник: [Гиалуроновый (ежедневно)](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green) + [Розовый с кислотами (2–3 раза в неделю)](https://geodemika.ru/r2.php?id=624&com=145231&art=253398298&s=bot_pink)  \n"
                "• Увлажнение: [Anti Acne на Т-зону](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
                "• Дополнительно: [Праймер — матирует и выравнивает](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
        ),
        parse_mode=MARKDOWN
    )
    await callback.message.delete()


@router.callback_query(F.data == "skin_oily")
async def handle_skin_oily(callback: CallbackQuery):
    photo = FSInputFile("oil.jpeg")
    await callback.message.answer_photo(
        photo=photo,
        caption="У тебя активные сальные железы. Это не плохо — твоя кожа стареет медленнее. \n"
                "Рекомендуется: кислотные тоники, некомедогенные средства, лёгкие гели.  \n"
                "Рекомендованный уход с Geodemika: \n"
                "• Очищение: [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka) + [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) / [мицеллярная вода (вечером)](https://geodemika.ru/r2.php?id=624&com=145231&art=273052126&s=bot_micellar) + [скраб 2 раза в неделю](https://geodemika.ru/r2.php?id=624&com=145231&art=100897383&s=bot_scrab)  \n"
                "• Тоник: [Розовый кислотный тоник](https://geodemika.ru/r2.php?id=624&com=145231&art=253398298&s=bot_pink)  \n"
                "• Увлажнение: [Крем Anti Acne](https://geodemika.ru/r2.php?id=624&com=145231&art=301744536&s=bot_antiacne) + точечно при воспалениях  \n"
                "• Дополнительно: [Праймер — матирующий эффект на весь день](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)  \n"
                "Примечание: СКРАБ НЕ РЕКОМЕНДУЕТСЯ ДЛЯ ПРОБЛЕМНОЙ КОЖИ С АКТИВНЫМИ ВОСПАЛЕНИЯМИ",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
        ),
        parse_mode=MARKDOWN
    )
    await callback.message.delete()


@router.callback_query(F.data == "skin_sensitive")
async def handle_skin_sensitive(callback: CallbackQuery):
    photo = FSInputFile("chuvstv.jpeg")
    await callback.message.answer_photo(
        photo=photo,
        caption="Кожа склонна к раздражению. Избегай спиртов, агрессивных кислот и отдушек. \n"
                "Рекомендуется: успокаивающие компоненты — аллантоин, цинк, пантенол, центелла.  \n"
                "Рекомендованный уход с Geodemika: \n"
                "• Очищение: [Увлажняющее молочко](https://geodemika.ru/r2.php?id=624&com=145231&art=100893345&s=bot_moloko) или [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) + [пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka)  \n"
                "• Тоник: [Гиалуроновый с витамином C](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
                "• Увлажнение: [Крем с церамидами](https://geodemika.ru/r2.php?id=624&com=145231&art=119983372&s=bot_ceramides) или [Recovery Therapy](https://geodemika.ru/r2.php?id=624&com=145231&art=119980300&s=bot_recovery)  \n"
                "• Для глаз: [Крем-гель с васильком и скваланом](https://geodemika.ru/r2.php?id=624&com=145231&art=119982851&s=bot_eye)",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
        ),
        parse_mode=MARKDOWN
    )
    await callback.message.delete()


# Обработчик для начала теста
@router.callback_query(F.data == "skin_quiz")
async def start_skin_quiz(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SkinTest.question_1)
    await state.update_data(scores={"D": 0, "N": 0, "C": 0, "O": 0, "S": 0})
    await callback.message.answer(
        "**Как чувствует себя твоя кожа утром, до умывания?**",
        reply_markup=quiz_question_1_keyboard()
    )
    await callback.message.delete()


# Обработчик для вопроса 1
@router.callback_query(SkinTest.question_1)
async def process_question_1(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    scores = data["scores"]

    if callback.data == "q1_dry":
        scores["D"] += 1
    elif callback.data == "q1_normal":
        scores["N"] += 1
    elif callback.data == "q1_combo":
        scores["C"] += 1
    elif callback.data == "q1_oily":
        scores["O"] += 1

    await state.update_data(scores=scores)
    await state.set_state(SkinTest.question_2)
    await callback.message.answer(
        "**Как твоя кожа реагирует на умывание гелем/пенкой?**",
        reply_markup=quiz_question_2_keyboard()
    )
    await callback.message.delete()


# Обработчик для вопроса 2
@router.callback_query(SkinTest.question_2)
async def process_question_2(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    scores = data["scores"]

    if callback.data == "q2_dry":
        scores["D"] += 1
        scores["S"] += 1
    elif callback.data == "q2_normal":
        scores["N"] += 1
    elif callback.data == "q2_oily_combo":
        scores["O"] += 1
        scores["C"] += 1
    elif callback.data == "q2_sensitive":
        scores["S"] += 1

    await state.update_data(scores=scores)
    await state.set_state(SkinTest.question_3)
    await callback.message.answer(
        "**Как быстро появляется блеск в течение дня?**",
        reply_markup=quiz_question_3_keyboard()
    )
    await callback.message.delete()


# Обработчик для вопроса 3
@router.callback_query(SkinTest.question_3)
async def process_question_3(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    scores = data["scores"]

    if callback.data == "q3_dry":
        scores["D"] += 1
    elif callback.data == "q3_normal":
        scores["N"] += 1
    elif callback.data == "q3_combo":
        scores["C"] += 1
    elif callback.data == "q3_oily":
        scores["O"] += 1

    await state.update_data(scores=scores)
    await state.set_state(SkinTest.question_4)
    await callback.message.answer(
        "**Насколько часто возникают воспаления или высыпания?**",
        reply_markup=quiz_question_4_keyboard()
    )
    await callback.message.delete()


# Обработчик для вопроса 4
@router.callback_query(SkinTest.question_4)
async def process_question_4(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    scores = data["scores"]

    if callback.data == "q4_dry_normal":
        scores["D"] += 1
        scores["N"] += 1
    elif callback.data == "q4_combo":
        scores["C"] += 1
    elif callback.data == "q4_oily":
        scores["O"] += 1
    elif callback.data == "q4_sensitive":
        scores["S"] += 1

    await state.update_data(scores=scores)
    await state.set_state(SkinTest.question_5)
    await callback.message.answer(
        "**Как кожа реагирует на новые средства?**",
        reply_markup=quiz_question_5_keyboard()
    )
    await callback.message.delete()


# Обработчик для вопроса 5
@router.callback_query(SkinTest.question_5)
async def process_question_5(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    scores = data["scores"]

    if callback.data == "q5_normal":
        scores["N"] += 1
    elif callback.data == "q5_combo":
        scores["C"] += 1
    elif callback.data == "q5_sensitive_1":
        scores["S"] += 2
    elif callback.data == "q5_sensitive_2":
        scores["S"] += 2
        scores["O"] += 1

    await state.update_data(scores=scores)

    # Подсчёт результатов
    skin_types = {
        "D": "Сухая кожа",
        "N": "Нормальная кожа",
        "C": "Комбинированная кожа",
        "O": "Жирная кожа",
        "S": "Чувствительная кожа"
    }
    result_messages = {
        "D": "Твоя кожа склонна к сухости — ей не хватает влаги и липидов. \n"
             "Рекомендуется: деликатное очищение, тоники без спирта, средства с гиалуроновой кислотой, масла, сквалан.  \n"
             "Рекомендованный уход с Geodemika: \n"
             "• Очищение: [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) [молочко для снятия макияжа](https://geodemika.ru/r2.php?id=624&com=145231&art=100893345&s=bot_moloko) и [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka)  \n"
             "• Тоник: [Гиалуроновый с витамином C](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
             "• Увлажнение: [Увлажняющий крем с церамидами](https://geodemika.ru/r2.php?id=624&com=145231&art=119983372&s=bot_ceramides) + [Крем-гель для глаз](https://geodemika.ru/r2.php?id=624&com=145231&art=119982851&s=bot_eye) [Anti Age с пептидами (если кожа 30+)](https://geodemika.ru/r2.php?id=624&com=145231&art=119980783&s=bot_antiage)  \n"
             "• Дополнительно: [Праймер для мягкого сияния и защиты от макияжа](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)",
        "N": "У тебя сбалансированный тип кожи — без выраженной жирности или сухости. ✨\n"
             "Рекомендуется: мягкий уход, избегание кислот, поддержание увлажнения.  \n"
             "Рекомендованный уход с Geodemika: \n"
             "• Очищение: [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka) и [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) + [скраб 2 раза в неделю](https://geodemika.ru/r2.php?id=624&com=145231&art=100897383&s=bot_scrab)  \n"
             "• Тоник: [Гиалуроновый с витамином C](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
             "• Увлажнение: [Anti Age с пептидами (если кожа 30+)](https://geodemika.ru/r2.php?id=624&com=145231&art=119980783&s=bot_antiage) или [Recovery Therapy](https://geodemika.ru/r2.php?id=624&com=145231&art=119980300&s=bot_recovery)  \n"
             "• Дополнительно: [Праймер для гладкости и стойкости макияжа](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)  \n"
             "Примечание: СКРАБ НЕ РЕКОМЕНДУЕТСЯ ДЛЯ ПРОБЛЕМНОЙ КОЖИ С АКТИВНЫМИ ВОСПАЛЕНИЯМИ",
        "C": "Классика: жирная Т-зона, сухие щеки. \n"
             "Рекомендуется: разделённый уход — себорегулирующий на Т-зону, увлажняющий на остальное.  \n"
             "Рекомендованный уход с Geodemika: \n"
             "• Очищение: [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) + [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka)  \n"
             "• Тоник: [Гиалуроновый (ежедневно)](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green) + [Розовый с кислотами (2–3 раза в неделю)](https://geodemika.ru/r2.php?id=624&com=145231&art=253398298&s=bot_pink)  \n"
             "• Увлажнение: [Anti Acne на Т-зону](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
             "• Дополнительно: [Праймер — матирует и выравнивает](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)",
        "O": "У тебя активные сальные железы. Это не плохо — твоя кожа стареет медленнее. \n"
             "Рекомендуется: кислотные тоники, некомедогенные средства, лёгкие гели.  \n"
             "Рекомендованный уход с Geodemika: \n"
             "• Очищение: [Пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka) + [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) / [мицеллярная вода (вечером)](https://geodemika.ru/r2.php?id=624&com=145231&art=273052126&s=bot_micellar) + [скраб 2 раза в неделю](https://geodemika.ru/r2.php?id=624&com=145231&art=100897383&s=bot_scrab)  \n"
             "• Тоник: [Розовый кислотный тоник](https://geodemika.ru/r2.php?id=624&com=145231&art=253398298&s=bot_pink)  \n"
             "• Увлажнение: [Крем Anti Acne](https://geodemika.ru/r2.php?id=624&com=145231&art=301744536&s=bot_antiacne) + точечно при воспалениях  \n"
             "• Дополнительно: [Праймер — матирующий эффект на весь день](https://geodemika.ru/r2.php?id=624&com=145231&art=118154002&s=bot_primer)  \n"
             "Примечание: СКРАБ НЕ РЕКОМЕНДУЕТСЯ ДЛЯ ПРОБЛЕМНОЙ КОЖИ С АКТИВНЫМИ ВОСПАЛЕНИЯМИ",
        "S": "Кожа склонна к раздражению. Избегай спиртов, агрессивных кислот и отдушек. \n"
             "Рекомендуется: успокаивающие компоненты — аллантоин, цинк, пантенол, центелла.  \n"
             "Рекомендованный уход с Geodemika: \n"
             "• Очищение: [Увлажняющее молочко](https://geodemika.ru/r2.php?id=624&com=145231&art=100893345&s=bot_moloko) или [Гидрофильное масло](https://geodemika.ru/r2.php?id=624&com=145231&art=365943099&s=bot_gidro) + [пенка](https://geodemika.ru/r2.php?id=624&com=145231&art=235906781&s=bot_penka)  \n"
             "• Тоник: [Гиалуроновый с витамином C](https://geodemika.ru/r2.php?id=624&com=145231&art=253385247&s=bot_green)  \n"
             "• Увлажнение: [Крем с церамидами](https://geodemika.ru/r2.php?id=624&com=145231&art=119983372&s=bot_ceramides) или [Recovery Therapy](https://geodemika.ru/r2.php?id=624&com=145231&art=119980300&s=bot_recovery)  \n"
             "• Для глаз: [Крем-гель с васильком и скваланом](https://geodemika.ru/r2.php?id=624&com=145231&art=119982851&s=bot_eye)"
    }

    max_score = max(scores, key=scores.get)
    photo = FSInputFile(f"{max_score}.jpeg")
    result_text = result_messages[max_score]
    if scores["S"] >= 2:
        result_text += ""

    await callback.message.answer_photo(
        photo=photo,
        caption=f"Результат теста: {skin_types[max_score]}\n\n{result_text}",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]]
        ),
        parse_mode=MARKDOWN
    )
    await callback.message.delete()
    await state.clear()


# Обработчик для кнопки "Назад"
@router.callback_query(F.data.startswith("back_to_menu"))
async def handle_back_to_menu(callback: CallbackQuery, state: FSMContext):
    # Check if PDF message ID is included in callback data
    if ":" in callback.data:
        try:
            pdf_message_id = int(callback.data.split(":")[1])
            await callback.message.bot.delete_message(
                chat_id=callback.message.chat.id,
                message_id=pdf_message_id
            )
        except Exception as e:
            print(f"Ошибка при удалении PDF: {e}")
    photo_otv = FSInputFile("choice.jpeg")  # Assuming the photo is a .jpg file
    await callback.message.answer_photo(
        photo=photo_otv,
        caption="Я расскажу тебе обо всём, что у нас есть интересного. Выбирай, что тебе нравится!",
        reply_markup=main_menu_keyboard()
    )
    await callback.message.delete()
    await state.clear()


# Команда /news для администраторов
@router.message(F.text == "/news")
async def cmd_news_start(message: Message, state: FSMContext):
    user_id = message.from_user.id
    with session_scope() as session:
        user = session.query(User).filter_by(user_id=user_id).first()
        if not user or not user.is_admin:
            await message.answer("Эта команда доступна только администраторам.")
            return

    await state.set_state(NewsStates.waiting_for_news_text)
    await message.answer("Введите текст для рассылки или отправьте фото (опционально):")


@router.message(NewsStates.waiting_for_news_text)
async def process_news_text(message: Message, state: FSMContext):
    user_id = message.from_user.id
    news_text = message.text if message.text else None
    photo = message.photo if message.photo else None

    if photo:
        await state.update_data(news_photo=photo[-1].file_id)  # Use the highest quality photo
        await state.set_state(NewsStates.waiting_for_news_photo)
        await message.answer("Фото получено. Теперь введите текст для рассылки (или нажмите 'Отправить' без текста):")
    else:
        await state.update_data(news_text=news_text)
        await process_news_broadcast(message, state)


@router.message(NewsStates.waiting_for_news_photo)
async def process_news_photo(message: Message, state: FSMContext):
    news_text = message.text if message.text else None
    await state.update_data(news_text=news_text)
    await process_news_broadcast(message, state)


async def process_news_broadcast(message: Message, state: FSMContext):
    user_id = message.from_user.id
    data = await state.get_data()
    news_text = data.get("news_text")
    news_photo = data.get("news_photo")

    with session_scope() as session:
        user = session.query(User).filter_by(user_id=user_id).first()
        if not user or not user.is_admin:
            await message.answer("Только администраторы могут отправлять рассылку.")
            await state.clear()
            return

        # Получаем всех пользователей и проверяем подписку
        users = session.query(User).all()
        subscribed_users = [u for u in users if await is_user_subscribed(message.bot, u.user_id)]
        success_count = 0
        error_count = 0

        for user in subscribed_users:
            try:
                if news_photo and news_text:
                    await message.bot.send_photo(chat_id=user.user_id, photo=news_photo, caption=news_text)
                elif news_photo:
                    await message.bot.send_photo(chat_id=user.user_id, photo=news_photo)
                elif news_text:
                    await message.bot.send_message(chat_id=user.user_id, text=news_text)
                success_count += 1
            except Exception as e:
                print(f"Ошибка при отправке сообщения пользователю {user.user_id}: {e}")
                error_count += 1

        await message.answer(
            f"Рассылка завершена!\nУспешно отправлено: {success_count} пользователей.\nОшибок: {error_count}."
        )

    await state.clear()
