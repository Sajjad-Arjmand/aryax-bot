from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.woocommerce import get_order, get_orders_by_phone, format_price, order_status_fa
from keyboards.keyboards import back_to_main
import logging

router = Router()

class TrackStates(StatesGroup):
    waiting_input = State()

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
    await state.clear()
    query = message.text.strip()

    # پیام "در حال جستجو"
    searching_msg = await message.answer("🔍 در حال جستجو، لطفاً منتظر بمانید...")

    try:
        # شماره سفارش: عدد خالص با هر طولی
        if query.isdigit():
            order = await get_order(query)
            if order:
                await searching_msg.delete()
                await send_order_info(message, [order])
            else:
                await searching_msg.edit_text(
                    f"❌ سفارشی با شماره «{query}» یافت نشد.\n"
                    "لطفاً شماره سفارش را دقیق وارد کنید.",
                    reply_markup=back_to_main()
                )
        else:
            # جستجو با شماره موبایل
            orders = await get_orders_by_phone(query)
            if orders:
                await searching_msg.delete()
                await send_order_info(message, orders)
            else:
                await searching_msg.edit_text(
                    "❌ سفارشی با این مشخصات یافت نشد.\n"
                    "لطفاً شماره سفارش یا شماره موبایل ثبت‌شده را وارد کنید.",
                    reply_markup=back_to_main()
                )
    except Exception as e:
        logging.error(f"Track order error: {e}")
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
        items_text = ", ".join([i['name'][:20] for i in items[:2]])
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