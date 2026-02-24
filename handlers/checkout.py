from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.woocommerce import create_order, format_price, update_order_status
from services.payment import request_payment, verify_payment
from keyboards.keyboards import back_to_main
from config import ADMIN_CHAT_ID
from aiogram import Bot

router = Router()

class CheckoutStates(StatesGroup):
    first_name = State()
    last_name = State()
    phone = State()
    email = State()
    address = State()
    city = State()
    confirm = State()

def cancel_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ انصراف", callback_data="back_main")]
    ])

@router.callback_query(F.data == "checkout")
async def checkout_start(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cart = data.get("cart", [])
    
    if not cart:
        await callback.answer("سبد خرید خالی است!", show_alert=True)
        return
    
    await state.set_state(CheckoutStates.first_name)
    await callback.message.edit_text(
        "📝 <b>ثبت سفارش</b>\n\nلطفاً اطلاعات ارسال را وارد کنید.\n\n"
        "👤 نام خود را وارد کنید:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )
    await callback.answer()

@router.message(CheckoutStates.first_name)
async def get_first_name(message: Message, state: FSMContext):
    await state.update_data(first_name=message.text.strip())
    await state.set_state(CheckoutStates.last_name)
    await message.answer("👤 نام خانوادگی:", reply_markup=cancel_keyboard())

@router.message(CheckoutStates.last_name)
async def get_last_name(message: Message, state: FSMContext):
    await state.update_data(last_name=message.text.strip())
    await state.set_state(CheckoutStates.phone)
    await message.answer("📱 شماره موبایل:", reply_markup=cancel_keyboard())

@router.message(CheckoutStates.phone)
async def get_phone(message: Message, state: FSMContext):
    phone = message.text.strip()
    if not phone.startswith(("09", "9", "+98")):
        await message.answer("❌ شماره موبایل معتبر نیست. مثال: 09121234567")
        return
    await state.update_data(phone=phone)
    await state.set_state(CheckoutStates.email)
    await message.answer(
        "📧 ایمیل (اختیاری - برای ارسال فاکتور):\n"
        "اگر ندارید عدد 0 بفرستید.",
        reply_markup=cancel_keyboard()
    )

@router.message(CheckoutStates.email)
async def get_email(message: Message, state: FSMContext):
    email = message.text.strip()
    if email == "0":
        email = ""
    await state.update_data(email=email)
    await state.set_state(CheckoutStates.city)
    await message.answer("🏙 شهر:", reply_markup=cancel_keyboard())

@router.message(CheckoutStates.city)
async def get_city(message: Message, state: FSMContext):
    await state.update_data(city=message.text.strip())
    await state.set_state(CheckoutStates.address)
    await message.answer("📍 آدرس کامل:", reply_markup=cancel_keyboard())

@router.message(CheckoutStates.address)
async def get_address(message: Message, state: FSMContext):
    await state.update_data(address=message.text.strip())
    
    data = await state.get_data()
    cart = data.get("cart", [])
    total = sum(i['price'] * i['quantity'] for i in cart)
    
    text = (
        "📋 <b>خلاصه سفارش</b>\n\n"
        f"👤 نام: {data['first_name']} {data['last_name']}\n"
        f"📱 موبایل: {data['phone']}\n"
        f"🏙 شهر: {data['city']}\n"
        f"📍 آدرس: {data['address']}\n\n"
        "<b>محصولات:</b>\n"
    )
    for item in cart:
        text += f"• {item['name']} × {item['quantity']} - {format_price(item['price'])}\n"
    text += f"\n💰 <b>جمع کل: {format_price(total)}</b>\n\n"
    text += "آیا اطلاعات صحیح است؟"
    
    await state.set_state(CheckoutStates.confirm)
    confirm_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ تأیید و پرداخت", callback_data="confirm_payment")],
        [InlineKeyboardButton(text="❌ انصراف", callback_data="back_main")],
    ])
    await message.answer(text, reply_markup=confirm_kb, parse_mode="HTML")

@router.callback_query(F.data == "confirm_payment", CheckoutStates.confirm)
async def confirm_payment(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    cart = data.get("cart", [])
    total = int(sum(i['price'] * i['quantity'] for i in cart))
    
    await callback.message.edit_text("⏳ در حال ثبت سفارش...")
    
    # ثبت سفارش در ووکامرس
    line_items = [{"product_id": int(i['id']), "quantity": i['quantity']} for i in cart]
    order = await create_order(
        first_name=data['first_name'],
        last_name=data['last_name'],
        phone=data['phone'],
        email=data.get('email', ''),
        address=data['address'],
        city=data['city'],
        items=line_items,
        note=f"ثبت از ربات تلگرام | آیدی: @{callback.from_user.username or callback.from_user.id}"
    )
    
    if not order:
        await callback.message.edit_text(
            "❌ خطا در ثبت سفارش. لطفاً دوباره تلاش کنید یا با پشتیبانی تماس بگیرید.",
            reply_markup=back_to_main()
        )
        return
    
    order_id = order['id']
    
    # درخواست لینک پرداخت
    payment_result = await request_payment(
        amount_toman=total,
        description=f"سفارش شماره {order_id} - آریاکس",
        mobile=data['phone'],
        order_id=order_id
    )
    
    if payment_result['success']:
        # ذخیره track_id برای تأیید بعدی
        await state.update_data(
            track_id=payment_result['track_id'],
            order_id=order_id,
            order_total=total
        )
        
        text = (
            f"✅ <b>سفارش شماره {order_id} ثبت شد!</b>\n\n"
            f"💰 مبلغ قابل پرداخت: {format_price(total)}\n\n"
            "برای تکمیل خرید روی دکمه پرداخت کلیک کنید:\n\n"
            "⚠️ بعد از پرداخت، برای تأیید سفارش دکمه «تأیید پرداخت» را بزنید."
        )
        pay_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 پرداخت آنلاین", url=payment_result['url'])],
            [InlineKeyboardButton(text="✅ تأیید پرداخت", callback_data=f"verify_pay_{order_id}_{payment_result['track_id']}_{total}")],
            [InlineKeyboardButton(text="🏠 منوی اصلی", callback_data="back_main")],
        ])
        await callback.message.edit_text(text, reply_markup=pay_kb, parse_mode="HTML")
        
        # اطلاع به ادمین
        if ADMIN_CHAT_ID:
            admin_text = (
                f"🔔 <b>سفارش جدید #{order_id}</b>\n"
                f"👤 {data['first_name']} {data['last_name']}\n"
                f"📱 {data['phone']}\n"
                f"💰 {format_price(total)}\n"
                f"🏙 {data['city']} - {data['address']}"
            )
            await bot.send_message(ADMIN_CHAT_ID, admin_text, parse_mode="HTML")
    else:
        text = (
            f"✅ <b>سفارش شماره {order_id} ثبت شد!</b>\n\n"
            "⚠️ خطا در اتصال به درگاه پرداخت.\n"
            "لطفاً با پشتیبانی تماس بگیرید یا مستقیماً از سایت پرداخت کنید.\n\n"
            f"🔗 لینک پرداخت سایت:\nhttps://aryax.art/checkout/order-pay/{order_id}/"
        )
        await callback.message.edit_text(text, reply_markup=back_to_main(), parse_mode="HTML")
    
    # پاک کردن سبد
    await state.update_data(cart=[])
    await callback.answer()


@router.callback_query(F.data.startswith("verify_pay_"))
async def verify_pay_callback(callback: CallbackQuery, bot: Bot):
    """تأیید پرداخت بعد از برگشت کاربر"""
    parts = callback.data.split("_")
    # verify_pay_{order_id}_{track_id}_{total}
    order_id = parts[2]
    track_id = parts[3]
    total = int(parts[4])
    
    await callback.message.edit_text("⏳ در حال تأیید پرداخت...")
    
    result = await verify_payment(track_id=track_id, amount_toman=total)
    
    if result['success']:
        # آپدیت وضعیت سفارش در ووکامرس
        await update_order_status(
            order_id=order_id,
            status="processing",
            transaction_id=result['ref_id']
        )
        
        text = (
            f"🎉 <b>پرداخت تأیید شد!</b>\n\n"
            f"✅ سفارش شماره {order_id} با موفقیت ثبت و پرداخت شد.\n"
            f"🔖 کد پیگیری: {result['ref_id']}\n\n"
            "همکاران ما در اسرع وقت سفارش شما را ارسال خواهند کرد."
        )
        await callback.message.edit_text(text, reply_markup=back_to_main(), parse_mode="HTML")
        
        # اطلاع پرداخت موفق به ادمین
        if ADMIN_CHAT_ID:
            await bot.send_message(
                ADMIN_CHAT_ID,
                f"💚 <b>پرداخت موفق</b>\n"
                f"سفارش #{order_id} پرداخت شد.\n"
                f"کد پیگیری: {result['ref_id']}",
                parse_mode="HTML"
            )
    else:
        text = (
            f"❌ <b>پرداخت تأیید نشد</b>\n\n"
            f"سفارش شماره {order_id} ثبت شده ولی پرداخت تأیید نشد.\n\n"
            "اگر مبلغ از حساب کسر شده، با پشتیبانی تماس بگیرید:\n"
            "📱 05632017323"
        )
        await callback.message.edit_text(text, reply_markup=back_to_main(), parse_mode="HTML")
    
    await callback.answer()
