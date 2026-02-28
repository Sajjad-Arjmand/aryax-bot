from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.woocommerce import (
    get_products, get_product, get_bestsellers,
    get_categories, get_product_variations, format_price
)
from keyboards.keyboards import (
    shop_menu, products_list_keyboard, cart_keyboard, back_to_main
)
import math
import re
import logging

router = Router()
PER_PAGE = 8

class ShopStates(StatesGroup):
    searching = State()

def is_in_stock(product):
    return product.get('stock_status') == 'instock'

def clean_description(desc: str) -> str:
    """اولین پاراگراف معنادار توضیحات رو برمیگردونه"""
    # حذف تگ‌های HTML
    text = re.sub(r'<[^>]+>', ' ', desc)
    # حذف فاصله‌های اضافه
    text = re.sub(r'\s+', ' ', text).strip()
    # جدا کردن جملات با نقطه
    sentences = [s.strip() for s in text.split('.') if len(s.strip()) > 20]
    if not sentences:
        return ""
    # اولین ۲-۳ جمله رو برمیگردونه
    result = '. '.join(sentences[:3]) + '.'
    return result[:350]

def product_detail_keyboard(product_id, variations, page_back="products_all_1"):
    buttons = []
    if variations:
        size_row = []
        for v in variations:  # محدودیت تعداد برداشته شد - همه active variations
            size_label = v.get('size_label', '')
            price = v.get('price', '0')
            size_row.append(
                InlineKeyboardButton(
                    text=f"{size_label} | {format_price(price)}",
                    callback_data=f"addvar_{product_id}_{v['id']}_{price}"
                )
            )
            if len(size_row) == 2:
                buttons.append(size_row)
                size_row = []
        if size_row:
            buttons.append(size_row)
    else:
        buttons.append([InlineKeyboardButton(text="🛒 افزودن به سبد خرید", callback_data=f"add_cart_{product_id}")])

    buttons.append([InlineKeyboardButton(text="🔙 بازگشت به لیست", callback_data=page_back)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@router.callback_query(F.data == "shop")
async def shop(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text("⏳ در حال بارگذاری...", reply_markup=None)
    products = await get_bestsellers(4)
    text = "🛒 <b>فروشگاه آریاکس</b>\n\n"
    if products:
        text += "🔥 <b>پرفروش‌ترین‌ها:</b>\n"
        for p in products:
            price = format_price(p.get('price', '0'))
            stock = "✅ موجود" if is_in_stock(p) else "❌ ناموجود"
            text += f"• {p['name']} | {price} | {stock}\n"
        text += "\n"
    text += "از منوی زیر انتخاب کنید:"
    await callback.message.edit_text(text, reply_markup=shop_menu(), parse_mode="HTML")

async def show_products(callback, type_key, page):
    params = {"page": page, "per_page": PER_PAGE}
    if type_key == "best":
        params["orderby"] = "popularity"
    elif type_key.startswith("c"):
        params["category"] = type_key[1:]
    else:
        # همه محصولات: جدیدترین اول
        params["orderby"] = "date"
        params["order"] = "desc"

    products = await get_products(**params)

    if type_key == "custom":
        products = [p for p in products if any(k in p['name'] for k in ['سفارشی', 'دلخواه'])]
    elif type_key == "ready":
        all_p = await get_products(per_page=100)
        products = [p for p in all_p if not any(k in p['name'] for k in ['سفارشی', 'دلخواه'])]
        start = (page - 1) * PER_PAGE
        total = math.ceil(len(products) / PER_PAGE)
        products = products[start:start + PER_PAGE]
        if not products:
            await callback.message.edit_text("محصولی یافت نشد.", reply_markup=back_to_main())
            await callback.answer()
            return
        await callback.message.edit_text(
            f"✅ <b>تابلوهای آماده</b> | صفحه {page}\n\nیک محصول انتخاب کنید:",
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
    await callback.message.edit_text(
        f"📦 <b>{title}</b> | صفحه {page}\n\nیک محصول انتخاب کنید:",
        reply_markup=products_list_keyboard(products, page, 99, type_key),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("products_"))
async def products_handler(callback: CallbackQuery):
    await callback.answer()
    parts = callback.data.split("_")
    type_key = parts[1]
    page = int(parts[2])
    await show_products(callback, type_key, page)

@router.callback_query(F.data.startswith("cat_"))
async def category_handler(callback: CallbackQuery):
    await callback.answer()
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
    await callback.message.edit_text(
        f"📂 <b>تابلو {cat_name}</b>\n\nیک محصول انتخاب کنید:",
        reply_markup=products_list_keyboard(products, 1, 99, f"c{cat_id}"),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("product_"))
async def product_detail(callback: CallbackQuery):
    await callback.answer()
    parts = callback.data.split("_")
    product_id = parts[1]
    type_key = parts[2] if len(parts) > 2 else "all"
    page = parts[3] if len(parts) > 3 else "1"

    product = await get_product(product_id)
    if not product:
        await callback.answer("محصول یافت نشد!", show_alert=True)
        return

    name = product['name']
    is_variable = product.get('type') == 'variable'
    price_val = product.get('price', '0')
    stock = "✅ موجود" if is_in_stock(product) else "❌ ناموجود"

    # قیمت: متغیر = "شروع قیمت از" | ساده = "هزینه طراحی"
    if is_variable:
        price_label = f"💰 شروع قیمت از: {format_price(price_val)}"
    else:
        price_label = f"💰 هزینه طراحی: {format_price(price_val)}"

    # توضیحات: اول short_description بعد description
    desc_raw = product.get('short_description', '') or product.get('description', '')
    desc_clean = clean_description(desc_raw)
    back_data = f"products_{type_key}_{page}"

    # دریافت variations فعال
    variations = []
    if is_variable:
        all_variations = await get_product_variations(product_id)
        # فقط variationهایی که purchasable هستن (تیک "فعال برای فروش" دارن)
        variations = [v for v in all_variations if v.get('purchasable')]

    caption = f"🖼 <b>{name}</b>\n\n{price_label}\n📦 وضعیت: {stock}\n"
    if desc_clean:
        caption += f"\n📝 {desc_clean}\n"
    if variations:
        caption += "\n👇 <b>سایز مورد نظر را انتخاب کنید:</b>"
    
    # ارسال عکس محصول
    images = product.get('images', [])
    image_url = images[0]['src'] if images else None

    keyboard = product_detail_keyboard(product_id, variations, back_data)

    try:
        if image_url:
            await callback.message.answer_photo(
                photo=image_url,
                caption=caption,
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await callback.message.delete()
        else:
            await callback.message.edit_text(caption, reply_markup=keyboard, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Product photo error: {e}")
        await callback.message.edit_text(caption, reply_markup=keyboard, parse_mode="HTML")

    await callback.answer()

@router.callback_query(F.data.startswith("addvar_"))
async def add_variation_to_cart(callback: CallbackQuery, state: FSMContext):
    # addvar_{product_id}_{variation_id}_{price}
    parts = callback.data.split("_")
    product_id = parts[1]
    variation_id = parts[2]
    price = float(parts[3])

    product = await get_product(product_id)
    if not product:
        await callback.answer("خطا!", show_alert=True)
        return

    data = await state.get_data()
    cart = data.get("cart", [])

    for item in cart:
        if item['id'] == variation_id:
            await callback.answer("این محصول قبلاً به سبد اضافه شده!", show_alert=True)
            return

    # پیدا کردن label سایز
    variations = await get_product_variations(product_id)
    size_label = ""
    for v in variations:
        if str(v['id']) == variation_id:
            size_label = v.get('size_label', '')
            break

    cart.append({
        "id": variation_id,
        "name": f"{product['name']} ({size_label})",
        "price": price,
        "quantity": 1
    })
    await state.update_data(cart=cart)

    total = sum(i['price'] * i['quantity'] for i in cart)
    text = (
        f"✅ به سبد اضافه شد!\n\n"
        f"🛒 <b>سبد خرید ({len(cart)} محصول)</b>\n"
    )
    for item in cart:
        text += f"• {item['name']} - {format_price(item['price'])}\n"
    text += f"\n💰 <b>جمع کل: {format_price(total)}</b>"

    await callback.message.answer(text, reply_markup=cart_keyboard(cart), parse_mode="HTML")
    await callback.answer("✅ به سبد اضافه شد!")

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
        await message.answer(f"❌ محصولی با عبارت «{query}» یافت نشد.", reply_markup=back_to_main())
        return
    await message.answer(
        f"🔍 نتایج جستجو برای «{query}»:\n\nیک محصول انتخاب کنید:",
        reply_markup=products_list_keyboard(products, 1, 1, "all"),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("add_cart_"))
async def add_to_cart(callback: CallbackQuery, state: FSMContext):
    product_id = callback.data.split("_")[-1]
    product = await get_product(product_id)
    if not product:
        await callback.answer("خطا در دریافت محصول!", show_alert=True)
        return

    data = await state.get_data()
    cart = data.get("cart", [])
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
    text = f"✅ «{product['name']}» به سبد اضافه شد!\n\n🛒 <b>سبد خرید ({len(cart)} محصول)</b>\n"
    for item in cart:
        text += f"• {item['name']} - {format_price(item['price'])}\n"
    text += f"\n💰 <b>جمع کل: {format_price(total)}</b>"
    await callback.message.answer(text, reply_markup=cart_keyboard(cart), parse_mode="HTML")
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