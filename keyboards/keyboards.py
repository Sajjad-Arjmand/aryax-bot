from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import PHONE, EMAIL, INSTAGRAM, TELEGRAM_CHANNEL, SAMPLE_CHANNEL, GOOGLE_MAP, ADDRESS, WORK_HOURS

IDEA_CHANNEL = "idea_matn_aryax"

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🛒 خرید تابلو", callback_data="shop"),
            InlineKeyboardButton(text="💰 دارایی‌های من", callback_data="wallet"),
        ],
        [
            InlineKeyboardButton(text="📦 پیگیری سفارش", callback_data="track_order"),
            InlineKeyboardButton(text="📋 سفارشات من", callback_data="my_orders"),
        ],
        [
            InlineKeyboardButton(text="💬 پشتیبانی آنلاین", callback_data="support"),
            InlineKeyboardButton(text="📞 تماس با ما", callback_data="contact"),
        ],
        [
            InlineKeyboardButton(text="🖼 نمونه کار", url=f"https://t.me/{SAMPLE_CHANNEL}"),
            InlineKeyboardButton(text="💡 ایده متن تابلو", url=f"https://t.me/{IDEA_CHANNEL}"),
        ],
    ])

def contact_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📱 تماس تلفنی", callback_data="show_phone"),
            InlineKeyboardButton(text="📧 ارسال ایمیل", callback_data="show_email"),
        ],
        [
            InlineKeyboardButton(text="📸 اینستاگرام", url=f"https://instagram.com/{INSTAGRAM}"),
            InlineKeyboardButton(text="✈️ کانال تلگرام", url=f"https://t.me/{TELEGRAM_CHANNEL}"),
        ],
        [InlineKeyboardButton(text="📍 آدرس روی نقشه", url=GOOGLE_MAP)],
        [InlineKeyboardButton(text=f"🕐 {WORK_HOURS}", callback_data="noop")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_main")],
    ])

def shop_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 جستجوی محصول", callback_data="search_product")],
        [
            InlineKeyboardButton(text="📦 همه محصولات", callback_data="products_all_1"),
            InlineKeyboardButton(text="🔥 پرفروش‌ترین‌ها", callback_data="products_best_1"),
        ],
        [
            InlineKeyboardButton(text="🖼 تابلو شاسی", callback_data="cat_شاسی"),
            InlineKeyboardButton(text="🎵 تابلو موزیکال", callback_data="cat_موزیکال"),
        ],
        [
            InlineKeyboardButton(text="✅ تابلو آماده", callback_data="products_ready_1"),
            InlineKeyboardButton(text="🎨 تابلو سفارشی", callback_data="products_custom_1"),
        ],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_main")],
    ])

def products_list_keyboard(products, page, total_pages, type_key):
    buttons = []
    for p in products:
        name = p['name'][:35]
        buttons.append([InlineKeyboardButton(text=f"🖼 {name}", callback_data=f"product_{p['id']}_{type_key}_{page}")])
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton(text="◀️ قبلی", callback_data=f"products_{type_key}_{page-1}"))
    nav.append(InlineKeyboardButton(text=f"📄 {page}/{total_pages}", callback_data="noop"))
    if page < total_pages:
        nav.append(InlineKeyboardButton(text="بعدی ▶️", callback_data=f"products_{type_key}_{page+1}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(text="🔙 بازگشت به فروشگاه", callback_data="shop")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def cart_keyboard(cart_items):
    buttons = []
    for i, item in enumerate(cart_items):
        name = item['name'][:25]
        buttons.append([InlineKeyboardButton(text=f"❌ {name}", callback_data=f"remove_cart_{i}")])
    buttons.append([InlineKeyboardButton(text="✅ ثبت سفارش و پرداخت", callback_data="checkout")])
    buttons.append([InlineKeyboardButton(text="🛍 ادامه خرید", callback_data="shop")])
    buttons.append([InlineKeyboardButton(text="🗑 خالی کردن سبد", callback_data="clear_cart")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def support_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨‍💼 اتصال به پشتیبان انسانی", callback_data="human_support")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_main")],
    ])

def back_to_main():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 منوی اصلی", callback_data="back_main")]
    ])