from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.wallet import get_wallet, request_withdrawal, get_transactions
from services.payment import request_payment
from services.wallet import add_cash
from keyboards.keyboards import back_to_main
from config import ADMIN_CHAT_ID
from aiogram import Bot

router = Router()

class WalletStates(StatesGroup):
    charge_amount = State()
    withdraw_amount = State()
    withdraw_card = State()

def wallet_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 شارژ کیف پول", callback_data="wallet_charge")],
        [InlineKeyboardButton(text="💸 درخواست برداشت", callback_data="wallet_withdraw")],
        [InlineKeyboardButton(text="📋 تاریخچه تراکنش‌ها", callback_data="wallet_history")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_main")],
    ])

@router.callback_query(F.data == "wallet")
async def wallet_home(callback: CallbackQuery):
    user_id = callback.from_user.id
    wallet = await get_wallet(user_id)
    
    text = (
        "💰 <b>دارایی‌های من</b>\n\n"
        f"💵 موجودی نقدی: <b>{int(wallet['cash']):,} تومان</b>\n"
        f"🎁 اعتبار هدیه: <b>{int(wallet['credit']):,} تومان</b>\n"
        f"─────────────────\n"
        f"📊 جمع کل: <b>{int(wallet['cash'] + wallet['credit']):,} تومان</b>\n\n"
        "⚠️ برداشت فقط از موجودی نقدی امکان‌پذیر است."
    )
    await callback.message.edit_text(text, reply_markup=wallet_menu(), parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data == "wallet_charge")
async def wallet_charge_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(WalletStates.charge_amount)
    await callback.message.edit_text(
        "💳 <b>شارژ کیف پول</b>\n\n"
        "مبلغ مورد نظر را به تومان وارد کنید:\n"
        "(حداقل ۱۰,۰۰۰ تومان)",
        parse_mode="HTML",
        reply_markup=back_to_main()
    )
    await callback.answer()

@router.message(WalletStates.charge_amount)
async def wallet_charge_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text.strip().replace(",", "").replace("،", ""))
        if amount < 10000:
            await message.answer("❌ حداقل مبلغ شارژ ۱۰,۰۰۰ تومان است.")
            return
    except ValueError:
        await message.answer("❌ لطفاً یک عدد معتبر وارد کنید.")
        return
    
    await state.clear()
    
    payment_result = await request_payment(
        amount_toman=amount,
        description=f"شارژ کیف پول - کاربر {message.from_user.id}",
        mobile="",
        order_id=message.from_user.id
    )
    
    if payment_result['success']:
        await state.update_data(charge_amount=amount, charge_track_id=payment_result['track_id'])
        pay_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 پرداخت آنلاین", url=payment_result['url'])],
            [InlineKeyboardButton(text="✅ تأیید پرداخت", callback_data=f"wallet_verify_{payment_result['track_id']}_{amount}")],
            [InlineKeyboardButton(text="🏠 منوی اصلی", callback_data="back_main")],
        ])
        await message.answer(
            f"💳 برای شارژ <b>{amount:,} تومان</b> روی دکمه پرداخت کلیک کنید:\n\n"
            "بعد از پرداخت دکمه تأیید را بزنید.",
            reply_markup=pay_kb,
            parse_mode="HTML"
        )
    else:
        await message.answer(
            "❌ خطا در اتصال به درگاه پرداخت.",
            reply_markup=back_to_main()
        )

@router.callback_query(F.data.startswith("wallet_verify_"))
async def wallet_verify(callback: CallbackQuery, bot: Bot):
    parts = callback.data.split("_")
    track_id = parts[2]
    amount = int(parts[3])
    user_id = callback.from_user.id
    
    from services.payment import verify_payment
    result = await verify_payment(track_id=track_id, amount_toman=amount)
    
    if result['success']:
        await add_cash(user_id, amount, f"شارژ کیف پول - ref: {result['ref_id']}")
        wallet = await get_wallet(user_id)
        await callback.message.edit_text(
            f"✅ <b>کیف پول با موفقیت شارژ شد!</b>\n\n"
            f"💵 مبلغ: {amount:,} تومان\n"
            f"📊 موجودی نقدی: {int(wallet['cash']):,} تومان",
            reply_markup=wallet_menu(),
            parse_mode="HTML"
        )
        if ADMIN_CHAT_ID:
            await bot.send_message(
                ADMIN_CHAT_ID,
                f"💚 شارژ کیف پول\n👤 کاربر: {callback.from_user.full_name} ({user_id})\n💰 مبلغ: {amount:,} تومان",
            )
    else:
        await callback.message.edit_text(
            "❌ پرداخت تأیید نشد. اگر مبلغ کسر شده با پشتیبانی تماس بگیرید.",
            reply_markup=back_to_main()
        )
    await callback.answer()

@router.callback_query(F.data == "wallet_withdraw")
async def wallet_withdraw_start(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    wallet = await get_wallet(user_id)
    
    if wallet["cash"] < 10000:
        await callback.answer("موجودی نقدی شما برای برداشت کافی نیست (حداقل ۱۰,۰۰۰ تومان)", show_alert=True)
        return
    
    await state.set_state(WalletStates.withdraw_amount)
    await callback.message.edit_text(
        f"💸 <b>درخواست برداشت</b>\n\n"
        f"موجودی نقدی شما: <b>{int(wallet['cash']):,} تومان</b>\n\n"
        "مبلغ مورد نظر برای برداشت را وارد کنید:",
        parse_mode="HTML",
        reply_markup=back_to_main()
    )
    await callback.answer()

@router.message(WalletStates.withdraw_amount)
async def wallet_withdraw_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text.strip().replace(",", "").replace("،", ""))
        if amount < 10000:
            await message.answer("❌ حداقل مبلغ برداشت ۱۰,۰۰۰ تومان است.")
            return
    except ValueError:
        await message.answer("❌ لطفاً یک عدد معتبر وارد کنید.")
        return
    
    wallet = await get_wallet(message.from_user.id)
    if amount > wallet["cash"]:
        await message.answer(f"❌ موجودی نقدی شما {int(wallet['cash']):,} تومان است.")
        return
    
    await state.update_data(withdraw_amount=amount)
    await state.set_state(WalletStates.withdraw_card)
    await message.answer(
        "💳 شماره کارت ۱۶ رقمی خود را وارد کنید:",
        reply_markup=back_to_main()
    )

@router.message(WalletStates.withdraw_card)
async def wallet_withdraw_card(message: Message, state: FSMContext, bot: Bot):
    card = message.text.strip().replace("-", "").replace(" ", "")
    if not card.isdigit() or len(card) != 16:
        await message.answer("❌ شماره کارت نامعتبر است. ۱۶ رقم وارد کنید.")
        return
    
    data = await state.get_data()
    amount = data["withdraw_amount"]
    user_id = message.from_user.id
    
    await state.clear()
    
    success = await request_withdrawal(user_id, amount, card)
    if success:
        await message.answer(
            f"✅ <b>درخواست برداشت ثبت شد</b>\n\n"
            f"💰 مبلغ: {amount:,} تومان\n"
            f"💳 کارت: {card[:4]}****{card[-4:]}\n\n"
            "درخواست شما بررسی و در اسرع وقت واریز خواهد شد.",
            reply_markup=back_to_main(),
            parse_mode="HTML"
        )
        if ADMIN_CHAT_ID:
            await bot.send_message(
                ADMIN_CHAT_ID,
                f"💸 <b>درخواست برداشت</b>\n"
                f"👤 {message.from_user.full_name} ({user_id})\n"
                f"💰 {amount:,} تومان\n"
                f"💳 {card}",
                parse_mode="HTML"
            )
    else:
        await message.answer("❌ خطا در ثبت درخواست. لطفاً دوباره تلاش کنید.", reply_markup=back_to_main())

@router.callback_query(F.data == "wallet_history")
async def wallet_history(callback: CallbackQuery):
    user_id = callback.from_user.id
    transactions = await get_transactions(user_id)
    
    if not transactions:
        await callback.message.edit_text(
            "📋 تاریخچه‌ای یافت نشد.",
            reply_markup=wallet_menu()
        )
        await callback.answer()
        return
    
    type_emoji = {"cash": "💵", "credit": "🎁", "deduct": "🛒", "withdrawal": "💸"}
    text = "📋 <b>آخرین تراکنش‌ها:</b>\n\n"
    for t in transactions:
        emoji = type_emoji.get(t["type"], "💰")
        sign = "+" if t["amount"] > 0 else ""
        text += f"{emoji} {t['description']}\n   {sign}{int(t['amount']):,} تومان | {t['date']}\n\n"
    
    await callback.message.edit_text(text, reply_markup=wallet_menu(), parse_mode="HTML")
    await callback.answer()