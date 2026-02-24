from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.woocommerce import (
    get_products, get_product, get_bestsellers, 
    get_categories, format_price
)
from keyboards.keyboards import (
    shop_menu, products_list_keyboard, product_card_keyboard, 
    cart_keyboard, back_to_main
)
import math

router = Router()
PER_PAGE = 8

class ShopStates(StatesGroup):
    searching = State()
    checkout_name = State()
    checkout_phone = State()
    checkout_email = State()
    checkout_address = State()
    checkout_city = State()

# ───── منوی فروشگاه ─────
@router.callback_query(F.data == "shop")
async def shop(callback: CallbackQuery):
    products = await get_bestsellers(4)
    text = "🛒 <b>فروشگاه آریاکس</b>\n\n"
    
    if products:
        text += "🔥 <b>پرفروش‌ترین‌ها:</b>\n"
        for p in products:
            price = format_price(p.get('price', '0'))
            stock = "✅ موجود" if p.get('in_stock') else "❌ ناموجود"
            text += f"• {p['name']} | {price} | {stock}\n"
        text += "\n"
    
    text += "از منوی زیر انتخاب کنید:"
    await callback.message.edit_text(text, reply_markup=shop_menu(), parse_mode="HTML")
    await callback.answer()

# ───── لیست محصولات ─────
async def show_products(callback, type_key, page, extra_params={}):
    params = {"page": page, "per_page": PER_PAGE}
    
    if type_key == "all":
        pass
    elif type_key == "best":
        params["orderby"] = "popularity"
    elif type_key == "ready":
        params["search"] = "آماده"
    elif type_key == "custom":
        pass  # فیلتر بعد از دریافت
    elif type_key.startswith("c"):
        params["category"] = type_key[1:]
    
    products = await get_products(**params)
    
    # فیلتر تابلو سفارشی و آماده
    if type_key == "custom":
        products = [p for p in products if any(k in p['name'] for k in ['سفارشی', 'دلخواه'])]
    elif type_key == "ready":
        all_p = await get_products(per_page=100)
        products = [p for p in all_p if not any(k in p['name'] for k in ['سفارشی', 'دلخواه'])]
        # صفحه‌بندی دستی
        start = (page - 1) * PER_PAGE
        total = math.ceil(len(products) / PER_PAGE)
        products = products[start:start + PER_PAGE]
        
        if not products:
            await callback.message.edit_text("محصولی یافت نشد.", reply_markup=back_to_main())
            await callback.answer()
            return
        
        text = f"✅ <b>تابلوهای آماده</b> | صفحه {page}\n\nیک محصول انتخاب کنید:"
        await callback.message.edit_text(
            text, 
            reply_markup=products_list_keyboard(products, page, total, type_key),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    
    if not products:
        await callback.message.edit_text("محصولی یافت نشد.", reply_markup=back_to_main())
        await callback.answer()
        return
    
    titles = {"all": "همه محصولات", "best": "پرفروش‌ترین‌ها", "custom": "تابلوهای سفارشی"}
    title = titles.get(type_key, "محصولات")
    
    text = f"📦 <b>{title}</b> | صفحه {page}\n\nیک محصول انتخاب کنید:"
    await callback.message.edit_text(
        text,
        reply_markup=products_list_keyboard(products, page, 99, type_key),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("products_"))
async def products_handler(callback: CallbackQuery):
    parts = callback.data.split("_")
    type_key = parts[1]
    page = int(parts[2])
    await show_products(callback, type_key, page)

# ───── دسته‌بندی ─────
@router.callback_query(F.data.startswith("cat_"))
async def category_handler(callback: CallbackQuery):
    cat_name = callback.data[4:]
    categories = await get_categories()
    cat_id = None
    for c in categories:
        if cat_name in c['name']:
            cat_id = c['id']
            break
    
    if not cat_id:
        await callback.answer("دسته‌بندی یافت نشد!", show_alert=True)
        return
    
    products = await get_products(category=cat_id, per_page=PER_PAGE)
    if not products:
        await callback.message.edit_text("محصولی در این دسته‌بندی یافت نشد.", reply_markup=back_to_main())
        await callback.answer()
        return
    
    text = f"📂 <b>تابلو {cat_name}</b>\n\nیک محصول انتخاب کنید:"
    await callback.message.edit_text(
        text,
        reply_markup=products_list_keyboard(products, 1, 99, f"c{cat_id}"),
        parse_mode="HTML"
    )
    await callback.answer()

# ───── جزئیات محصول ─────
@router.callback_query(F.data.startswith("product_"))
async def product_detail(callback: CallbackQuery):
    parts = callback.data.split("_")
    product_id = parts[1]
    type_key = parts[2] if len(parts) > 2 else "all"
    page = parts[3] if len(parts) > 3 else "1"
    
    product = await get_product(product_id)
    if not product:
        await callback.answer("محصول یافت نشد!", show_alert=True)
        return
    
    name = product['name']
    price = format_price(product.get('price', '0'))
    stock = "✅ موجود" if product.get('in_stock') else "❌ ناموجود"
    desc = product.get('short_description', '') or product.get('description', '')
    # پاک‌سازی HTML تگ‌ها
    import re
    desc = re.sub('<[^<]+?>', '', desc).strip()[:300]
    
    text = (
        f"🖼 <b>{name}</b>\n\n"
        f"💰 قیمت: {price}\n"
        f"📦 وضعیت: {stock}\n"
    )
    if desc:
        text += f"\n📝 {desc}"
    
    back_data = f"products_{type_key}_{page}"
    await callback.message.edit_text(
        text,
        reply_markup=product_card_keyboard(product_id, back_data),
        parse_mode="HTML"
    )
    await callback.answer()

# ───── جستجو ─────
@router.callback_query(F.data == "search_product")
async def search_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(ShopStates.searching)
    await callback.message.edit_text(
        "🔍 <b>جستجوی محصول</b>\n\nنام یا کلیدواژه محصول مورد نظر را بنویسید:",
        parse_mode="HTML",
        reply_markup=back_to_main()
    )
    await callback.answer()

@router.message(ShopStates.searching)
async def search_results(message: Message, state: FSMContext):
    await state.clear()
    query = message.text.strip()
    products = await get_products(search=query, per_page=10)
    
    if not products:
        await message.answer(
            f"❌ محصولی با عبارت «{query}» یافت نشد.",
            reply_markup=back_to_main()
        )
        return
    
    text = f"🔍 نتایج جستجو برای «{query}»:\n\nیک محصول انتخاب کنید:"
    await message.answer(
        text,
        reply_markup=products_list_keyboard(products, 1, 1, "all"),
        parse_mode="HTML"
    )

# ───── سبد خرید ─────
@router.callback_query(F.data.startswith("add_cart_"))
async def add_to_cart(callback: CallbackQuery, state: FSMContext):
    product_id = callback.data.split("_")[-1]
    product = await get_product(product_id)
    
    if not product:
        await callback.answer("خطا در دریافت محصول!", show_alert=True)
        return
    
    if not product.get('in_stock'):
        await callback.answer("❌ این محصول موجود نیست!", show_alert=True)
        return
    
    data = await state.get_data()
    cart = data.get("cart", [])
    
    # بررسی تکراری
    for item in cart:
        if item['id'] == product_id:
            await callback.answer("این محصول قبلاً به سبد اضافه شده!", show_alert=True)
            return
    
    cart.append({
        "id": product_id,
        "name": product['name'],
        "price": float(product.get('price', 0)),
        "quantity": 1
    })
    await state.update_data(cart=cart)
    
    total = sum(i['price'] * i['quantity'] for i in cart)
    text = (
        f"✅ «{product['name']}» به سبد اضافه شد!\n\n"
        f"🛒 <b>سبد خرید شما ({len(cart)} محصول)</b>\n"
    )
    for item in cart:
        text += f"• {item['name']} - {format_price(item['price'])}\n"
    text += f"\n💰 <b>جمع کل: {format_price(total)}</b>"
    
    await callback.message.edit_text(text, reply_markup=cart_keyboard(cart), parse_mode="HTML")
    await callback.answer("✅ به سبد اضافه شد!")

@router.callback_query(F.data.startswith("remove_cart_"))
async def remove_from_cart(callback: CallbackQuery, state: FSMContext):
    index = int(callback.data.split("_")[-1])
    data = await state.get_data()
    cart = data.get("cart", [])
    
    if 0 <= index < len(cart):
        removed = cart.pop(index)
        await state.update_data(cart=cart)
        await callback.answer(f"❌ {removed['name']} از سبد حذف شد")
    
    if not cart:
        await callback.message.edit_text("🛒 سبد خرید شما خالی است.", reply_markup=back_to_main())
        return
    
    total = sum(i['price'] * i['quantity'] for i in cart)
    text = f"🛒 <b>سبد خرید ({len(cart)} محصول)</b>\n"
    for item in cart:
        text += f"• {item['name']} - {format_price(item['price'])}\n"
    text += f"\n💰 <b>جمع کل: {format_price(total)}</b>"
    
    await callback.message.edit_text(text, reply_markup=cart_keyboard(cart), parse_mode="HTML")

@router.callback_query(F.data == "clear_cart")
async def clear_cart(callback: CallbackQuery, state: FSMContext):
    await state.update_data(cart=[])
    await callback.message.edit_text("🗑 سبد خرید خالی شد.", reply_markup=back_to_main())
    await callback.answer()
