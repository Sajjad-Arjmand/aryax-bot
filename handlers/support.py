import re
import asyncio
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.ai_service import ask_ai
from services.woocommerce import get_product
from config import ADMIN_CHAT_ID
from aiogram import Bot

router = Router()

class SupportStates(StatesGroup):
    chatting = State()

def extract_product_ids(text: str) -> list:
    match = re.search(r'\[\[PRODUCTS:([\d,]+)\]\]', text)
    if match:
        return [pid.strip() for pid in match.group(1).split(',') if pid.strip()]
    match = re.search(r'\[\[PRODUCT:(\d+)\]\]', text)
    if match:
        return [match.group(1)]
    return []

def clean_response(text: str) -> str:
    text = re.sub(r'\[\[PRODUCTS:[\d,]+\]\]', '', text)
    text = re.sub(r'\[\[PRODUCT:\d+\]\]', '', text)
    return text.strip()

def multi_product_keyboard(products: list) -> InlineKeyboardMarkup:
    buttons = []
    for p in products:
        name = p['name'][:35]
        buttons.append([InlineKeyboardButton(
            text=f"🖼 {name}",
            callback_data=f"product_{p['id']}_support_1"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@router.callback_query(F.data == "support")
async def support_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SupportStates.chatting)
    await state.update_data(history=[], msg_count=0)
    await callback.message.edit_text(
        "💬 سلام! آریاکس کوچولو اینجاست 😊\n"
        "هر سوالی داری بپرس، کمکت میکنم!\n\n"
        "برای برگشت به منو /start بزن."
    )
    await callback.answer()

@router.message(SupportStates.chatting)
async def handle_support_message(message: Message, state: FSMContext):
    user_text = message.text.strip()

    waiting_msg = await message.answer("⏳")

    data = await state.get_data()
    history = data.get("history", [])
    msg_count = data.get("msg_count", 0) + 1

    enriched_message = f"[پیام شماره {msg_count} از کاربر]\n{user_text}"

    response = await ask_ai(enriched_message, history)

    await waiting_msg.delete()

    product_ids = extract_product_ids(response)
    clean_text = clean_response(response)

    history.append({"role": "user", "content": user_text})
    history.append({"role": "model", "content": clean_text})
    if len(history) > 12:
        history = history[-12:]

    await state.update_data(history=history, msg_count=msg_count)

    if product_ids:
        results = await asyncio.gather(*[get_product(pid) for pid in product_ids], return_exceptions=True)
        products = [p for p in results if p and not isinstance(p, Exception)]

        if products:
            await message.answer(clean_text, reply_markup=multi_product_keyboard(products))
        else:
            await message.answer(clean_text)
    else:
        await message.answer(clean_text)

@router.callback_query(F.data.startswith("products_support_"))
async def back_from_support_product(callback: CallbackQuery):
    from keyboards.keyboards import main_menu
    await callback.message.edit_text(
        "🏠 به منوی اصلی برگشتی.\nاگه سوالی داری /start بزن.",
        reply_markup=main_menu()
    )
    await callback.answer()

# ───── پاسخ ادمین به کاربر ─────
@router.message(F.text.startswith("/reply_"))
async def admin_reply(message: Message, bot: Bot):
    if message.from_user.id != ADMIN_CHAT_ID:
        return

    parts = message.text.split(" ", 1)
    if len(parts) < 2:
        await message.answer("فرمت: /reply_CHAT_ID متن پیام")
        return

    try:
        chat_id = int(parts[0].replace("/reply_", ""))
        reply_text = parts[1]
        await bot.send_message(
            chat_id,
            f"👨‍💼 <b>پشتیبانی آریاکس:</b>\n\n{reply_text}",
            parse_mode="HTML"
        )
        await message.answer("✅ پیام ارسال شد.")
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")
