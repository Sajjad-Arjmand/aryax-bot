from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from keyboards.keyboards import main_menu, contact_menu, back_to_main
from config import SHOP_NAME, ADDRESS, WORK_HOURS, PHONE, EMAIL

router = Router()

WELCOME_TEXT = (
    f"سلام دوست عزیز به «{SHOP_NAME}» خوش اومدی! 🎨\n\n"
    "من دستیار هوشمند آریاکس هستم؛ "
    "۲۴ ساعت شبانه‌روز و ۷ روز هفته آماده پاسخگویی به نیازهای شما هستم.\n\n"
    "چه کاری می‌خوای برات انجام بدم؟"
)

@router.message(CommandStart())
async def start(message: Message, state=None):
    if state:
        await state.clear()
    await message.answer(WELCOME_TEXT, reply_markup=main_menu())

@router.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery, state=None):
    if state:
        await state.clear()
    await callback.message.edit_text(WELCOME_TEXT, reply_markup=main_menu())
    await callback.answer()

@router.callback_query(F.data == "contact")
async def contact(callback: CallbackQuery):
    text = (
        "📞 <b>راه‌های ارتباطی آریاکس</b>\n\n"
        f"📍 <b>آدرس:</b> {ADDRESS}\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:"
    )
    await callback.message.edit_text(text, reply_markup=contact_menu(), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "show_phone")
async def show_phone(callback: CallbackQuery):
    # فرمت +98 برای کلیک‌پذیر شدن در تلگرام
    await callback.message.answer(
        f"📱 <b>تماس تلفنی:</b>\n\n"
        f"<a href='tel:{PHONE}'>{PHONE}</a>",
        parse_mode="HTML",
        reply_markup=back_to_main()
    )
    await callback.answer()

@router.callback_query(F.data == "show_email")
async def show_email(callback: CallbackQuery):
    await callback.message.answer(
        f"📧 <b>ایمیل:</b>\n\n"
        f"<a href='mailto:{EMAIL}'>{EMAIL}</a>",
        parse_mode="HTML",
        reply_markup=back_to_main()
    )
    await callback.answer()

@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery):
    await callback.answer()