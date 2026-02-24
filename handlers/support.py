from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.ai_service import ask_ai
from keyboards.keyboards import support_keyboard, back_to_main
from config import ADMIN_CHAT_ID
from aiogram import Bot
import logging

router = Router()

class SupportStates(StatesGroup):
    chatting = State()
    human_requested = State()

@router.callback_query(F.data == "support")
async def support_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SupportStates.chatting)
    await state.update_data(history=[])
    await callback.message.edit_text(
        "💬 <b>ارتباط آنلاین با پشتیبانی</b>\n\n"
        "سوال خود را بنویسید. من دستیار هوشمند آریاکس هستم و آماده پاسخگویی هستم! 🤖\n\n"
        "برای اتصال به پشتیبان انسانی از دکمه زیر استفاده کنید:",
        parse_mode="HTML",
        reply_markup=support_keyboard()
    )
    await callback.answer()

@router.message(SupportStates.chatting)
async def handle_support_message(message: Message, state: FSMContext):
    user_text = message.text.strip()
    
    await message.bot.send_chat_action(message.chat.id, "typing")
    
    data = await state.get_data()
    history = data.get("history", [])
    
    response = await ask_ai(user_text, history)
    
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": response})
    if len(history) > 12:
        history = history[-12:]
    
    await state.update_data(history=history)
    
    await message.answer(
        f"🤖 {response}",
        reply_markup=support_keyboard()
    )

@router.callback_query(F.data == "human_support")
async def human_support(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await state.set_state(SupportStates.human_requested)
    
    user = callback.from_user
    username = f"@{user.username}" if user.username else str(user.id)
    
    # اطلاع به ادمین - با مدیریت خطا
    if ADMIN_CHAT_ID:
        try:
            await bot.send_message(
                ADMIN_CHAT_ID,
                f"🆘 <b>درخواست پشتیبان انسانی</b>\n\n"
                f"👤 کاربر: {user.full_name}\n"
                f"🔗 آیدی: {username}\n"
                f"🆔 Chat ID: {user.id}\n\n"
                f"برای پاسخ: /reply_{user.id}",
                parse_mode="HTML"
            )
        except Exception as e:
            logging.error(f"خطا در ارسال پیام به ادمین: {e}")
            # ادامه میدیم حتی اگه پیام به ادمین نرسید
    
    await callback.message.edit_text(
        "👨‍💼 <b>درخواست شما ثبت شد!</b>\n\n"
        "همکاران ما در اسرع وقت با شما در تماس خواهند بود.\n\n"
        "⏰ ساعات کاری: همه روزه به جز جمعه، ۸ الی ۱۵\n\n"
        "در همین بازه زمانی می‌توانید با شماره زیر هم تماس بگیرید:\n"
        "📱 05632017323",
        parse_mode="HTML",
        reply_markup=back_to_main()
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
            parse_mode="HTML",
            reply_markup=back_to_main()
        )
        await message.answer("✅ پیام ارسال شد.")
    except Exception as e:
        await message.answer(f"❌ خطا: {e}")