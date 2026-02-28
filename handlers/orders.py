from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.woocommerce import get_order, get_orders_by_phone, format_price, order_status_fa
from services.sms import send_verification_code
from keyboards.keyboards import back_to_main
import logging
import random

router = Router()

class TrackStates(StatesGroup):
    waiting_input = State()
    waiting_verify = State()

@router.callback_query(F.data == "track_order")
async def track_order_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(TrackStates.waiting_input)
    await callback.message.edit_text(
        "📦 <b>پیگیری سفارش</b>\n\n"
        "شماره سفارش یا شماره موبایل خود را وارد کنید:",
        parse_mode="HTML",
        reply_markup=back_to_main()
    )
    await callback.answer()

@router.message(TrackStates.waiting_input)
async def track_order(message: Message, state: FSMContext):
    query = message.text.strip()
    searching_msg = await message.answer("🔍 در حال جستجو، لطفاً منتظر بمانید...")

    try:
        if query.isdigit() and len(query) < 8:
            # شماره سفارش
            order = await get_order(query)
            await state.clear()
            if order:
                await searching_msg.delete()
                await send_order_info(message, [order])
            else:
                await searching_msg.edit_text(
                    f"❌ سفارشی با شماره «{query}» یافت نشد.\n"
                    "لطفاً شماره سفارش را دقیق وارد کنید.",
                    reply_markup=back_to_main()
                )
        elif query.isdigit() and len(query) >= 8:
            # شماره موبایل - ارسال کد تایید
            code = str(random.randint(10000, 99999))
            sent = await send_verification_code(query, code)
            
            if sent:
                await state.update_data(verify_code=code, phone=query)
                await state.set_state(TrackStates.waiting_verify)
                await searching_msg.edit_text(
                    f"📱 کد تأیید به شماره {query} ارسال شد.\n\n"
                    "لطفاً کد ۵ رقمی را وارد کنید:",
                    reply_markup=back_to_main()
                )
            else:
                await state.clear()
                await searching_msg.edit_text(
                    "❌ خطا در ارسال کد تأیید. لطفاً دوباره تلاش کنید.",
                    reply_markup=back_to_main()
                )
        else:
            await state.clear()
            await searching_msg.edit_text(
                "❌ ورودی نامعتبر. لطفاً شماره سفارش یا شماره موبایل وارد کنید.",
                reply_markup=back_to_main()
            )
    except Exception as e:
        logging.error(f"Track order error: {e}")
        await state.clear()
        await searching_msg.edit_text(
            "❌ خطا در جستجو. لطفاً دوباره تلاش کنید.",
            reply_markup=back_to_main()
        )

@router.message(TrackStates.waiting_verify)
async def verify_code(message: Message, state: FSMContext):
    entered_code = message.text.strip()
    data = await state.get_data()
    
    correct_code = data.get("verify_code")
    phone = data.get("phone")
    
    if entered_code != correct_code:
        await message.answer(
            "❌ کد وارد شده اشتباه است. لطفاً دوباره وارد کنید:",
            reply_markup=back_to_main()
        )
        return
    
    await state.clear()
    searching_msg = await message.answer("🔍 در حال جستجو، لطفاً منتظر بمانید...")
    
    try:
        orders = await get_orders_by_phone(phone)
        if orders:
            await searching_msg.delete()
            await send_order_info(message, orders)
        else:
            await searching_msg.edit_text(
                "❌ سفارشی با این شماره موبایل یافت نشد.",
                reply_markup=back_to_main()
            )
    except Exception as e:
        logging.error(f"Track order by phone error: {e}")
        await searching_msg.edit_text(
            "❌ خطا در جستجو. لطفاً دوباره تلاش کنید.",
            reply_markup=back_to_main()
        )

async def send_order_info(message: Message, orders: list):
    text = "📦 <b>سفارشات شما:</b>\n\n"
    
    for order in orders[:3]:
        status = order_status_fa(order.get('status', ''))
        total = format_price(order.get('total', '0'))
        date = order.get('date_created', '')[:10]
        order_id = order.get('id')
        
        items = order.get('line_items', [])
        items_text = ", ".join([i['name'][:40] for i in items[:2]])  # از 20 به 40
        if len(items) > 2:
            items_text += f" و {len(items)-2} مورد دیگر"
        
        text += (
            f"🔹 <b>سفارش #{order_id}</b>\n"
            f"   📅 تاریخ: {date}\n"
            f"   📌 وضعیت: {status}\n"
            f"   💰 مبلغ: {total}\n"
            f"   🛍 محصولات: {items_text}\n\n"
        )
    
    await message.answer(text, reply_markup=back_to_main(), parse_mode="HTML")

@router.callback_query(F.data == "my_orders")
async def my_orders_start(callback: CallbackQuery, state: FSMContext):
    """سفارشات من - مستقیم به وارد کردن موبایل"""
    await state.set_state(TrackStates.waiting_input)
    await callback.message.edit_text(
        "📋 <b>سفارشات من</b>\n\n"
        "شماره موبایل ثبت‌شده هنگام سفارش را وارد کنید:",
        parse_mode="HTML",
        reply_markup=back_to_main()
    )
    await callback.answer()