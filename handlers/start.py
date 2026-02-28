from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from keyboards.keyboards import main_menu, contact_menu, back_to_main
from config import PHONE, EMAIL, ADDRESS, WORK_HOURS

router = Router()

WELCOME_TEXT = (
    "سلام به آریاکس خوش اومدی! 🎨\n\n"
    "اینجا میتونی تابلوهای شاسی و موزیکال سفارشی با کیفیت بالا سفارش بدی، "
    "قیمت بگیری و پیگیری سفارشت رو انجام بدی.\n\n"
    "همچنین یه دستیار هوشمند ۲۴ ساعته در خدمتته که هر سوالی درباره محصولات داری ازش بپرسی! 🤖"
)

@router.message(CommandStart())
async def start(message: Message):
    await message.answer(WELCOME_TEXT, reply_markup=main_menu())

@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery):
    try:
        await callback.message.edit_text(WELCOME_TEXT, reply_markup=main_menu())
    except Exception:
        await callback.message.answer(WELCOME_TEXT, reply_markup=main_menu())
    await callback.answer()

@router.callback_query(F.data == "contact")
async def contact(callback: CallbackQuery):
    text = (
        "📞 <b>تماس با آریاکس</b>\n\n"
        f"📱 تلفن: <code>{PHONE}</code>\n"
        f"📧 ایمیل: <code>{EMAIL}</code>\n"
        f"📍 آدرس: {ADDRESS}\n"
        f"🕐 ساعت کاری: {WORK_HOURS}"
    )
    await callback.message.edit_text(text, reply_markup=contact_menu(), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "show_phone")
async def show_phone(callback: CallbackQuery):
    await callback.answer(f"📱 {PHONE}", show_alert=True)

@router.callback_query(F.data == "show_email")
async def show_email(callback: CallbackQuery):
    await callback.answer(f"📧 {EMAIL}", show_alert=True)



@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery):
    await callback.answer()