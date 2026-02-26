import aiohttp
import time
import logging
from config import AVALAI_API_KEY
from services.woocommerce import get_all_site_content

SYSTEM_PROMPT = """تو دستیار هوشمند فروشگاه آریاکس هستی. آریاکس یک فروشگاه تخصصی تابلو شاسی، تابلو موزیکال و تابلوهای دیواری در بیرجند است.

قوانین مهم:
- اگر اطلاعات محصولات در پیام کاربر آمده، از آن استفاده کن و قیمت‌ها را مستقیم بگو
- برای پیگیری سفارش بگو: از منوی ربات گزینه پیگیری سفارش را بزن
- فقط وقتی واقعاً جواب نداری بگو با پشتیبانی تماس بگیرند
- همیشه به فارسی جواب بده، کوتاه و مفید

اطلاعات تماس: تلفن 05632017323 | ایمیل info@aryax.art | ساعت کاری: همه روزه به جز جمعه ۸ الی ۱۵"""

# کلمات کلیدی که نشون میده کاربر سوال محصولی داره
PRODUCT_KEYWORDS = [
    "تابلو", "قیمت", "محصول", "خرید", "موجود", "سفارش", "ارزان", "گران",
    "شاسی", "موزیکال", "دیواری", "اندازه", "ابعاد", "رنگ", "طرح",
    "چند", "تومان", "هزینه", "پرداخت", "معرفی", "بگو", "داری", "دارید",
    "نمونه", "کد", "سایز", "فروش"
]

def needs_product_context(message: str) -> bool:
    """آیا این پیام نیاز به اطلاعات محصولات داره؟"""
    message_lower = message.lower()
    return any(keyword in message_lower for keyword in PRODUCT_KEYWORDS)

_site_content_cache = None
_cache_time = 0
CACHE_TTL = 3600

async def get_site_context():
    global _site_content_cache, _cache_time
    try:
        if not _site_content_cache or time.time() - _cache_time > CACHE_TTL:
            content = await get_all_site_content()
            logging.info(f"Site content loaded: {len(content)} chars")
            _site_content_cache = content
            _cache_time = time.time()
        return _site_content_cache
    except Exception as e:
        logging.error(f"خطا در دریافت اطلاعات سایت: {e}")
        return None

async def ask_ai(user_message: str, conversation_history: list = None) -> str:
    try:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        if conversation_history:
            messages.extend(conversation_history[-6:])

        # فقط اگه سوال مربوط به محصوله اطلاعات سایت رو اضافه کن
        if needs_product_context(user_message):
            site_context = await get_site_context()
            if site_context:
                user_content = (
                    f"=== اطلاعات محصولات فروشگاه ===\n"
                    f"{site_context}\n"
                    f"=== پایان ===\n\n"
                    f"سوال: {user_message}"
                )
            else:
                user_content = user_message
        else:
            user_content = user_message

        messages.append({"role": "user", "content": user_content})

        headers = {
            "Authorization": f"Bearer {AVALAI_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "gpt-4o-mini",
            "messages": messages,
            "max_tokens": 400
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.avalai.ir/v1/chat/completions",
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as r:
                if r.status == 200:
                    data = await r.json()
                    return data["choices"][0]["message"]["content"]
                else:
                    error_text = await r.text()
                    logging.error(f"Avalai API error {r.status}: {error_text}")
                    return "متأسفم، در حال حاضر نمی‌توانم پاسخ دهم. لطفاً با پشتیبانی تماس بگیرید."
    except Exception as e:
        logging.error(f"AI Error: {e}")
        return "متأسفم، در حال حاضر نمی‌توانم پاسخ دهم. لطفاً با پشتیبانی تماس بگیرید."