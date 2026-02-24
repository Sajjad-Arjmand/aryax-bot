import aiohttp
import time
import logging
from config import AVALAI_API_KEY
from services.woocommerce import get_all_site_content

SYSTEM_PROMPT = """تو دستیار هوشمند فروشگاه آریاکس هستی. آریاکس یک فروشگاه تخصصی تابلو شاسی، تابلو موزیکال و تابلوهای دیواری در بیرجند است.

وظایف تو:
- پاسخ به سوالات مشتریان درباره محصولات
- راهنمایی برای خرید
- اطلاع‌رسانی درباره قیمت‌ها و موجودی
- پاسخ به سوالات متداول

اطلاعات تماس:
- تلفن: 05632017323
- ایمیل: info@aryax.art
- ساعت کاری: همه روزه به جز جمعه، ۸ الی ۱۵

همیشه به فارسی پاسخ بده. اگر سوالی خارج از حوزه فروشگاه بود، مودبانه بگو که فقط در مورد محصولات و خدمات آریاکس می‌توانی کمک کنی.
اگر جواب سوالی را نمی‌دانستی، بگو که با پشتیبانی تماس بگیرند.
پاسخ‌ها را کوتاه و مفید نگه دار."""

_site_content_cache = None
_cache_time = 0
CACHE_TTL = 3600  # ۱ ساعت

async def get_site_context():
    global _site_content_cache, _cache_time
    try:
        if not _site_content_cache or time.time() - _cache_time > CACHE_TTL:
            _site_content_cache = await get_all_site_content()
            _cache_time = time.time()
        return _site_content_cache
    except Exception as e:
        logging.error(f"خطا در دریافت اطلاعات سایت: {e}")
        # اگه WooCommerce در دسترس نبود، با اطلاعات پایه ادامه میدیم
        return "اطلاعات محصولات در حال حاضر در دسترس نیست."

async def ask_ai(user_message: str, conversation_history: list = None) -> str:
    try:
        site_context = await get_site_context()
        
        messages = []
        
        if conversation_history:
            messages.extend(conversation_history[-6:])
        
        messages.append({
            "role": "user",
            "content": f"اطلاعات به‌روز فروشگاه:\n{site_context}\n\nسوال مشتری: {user_message}"
        })
        
        headers = {
            "Authorization": f"Bearer {AVALAI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "gpt-4o-mini",
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
            "max_tokens": 500,
            "temperature": 0.7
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