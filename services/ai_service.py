import aiohttp
import time
import logging
from config import AVALAI_API_KEY
from services.woocommerce import get_all_site_content

SYSTEM_PROMPT = """تو دستیار هوشمند فروشگاه آریاکس هستی. آریاکس یک فروشگاه تخصصی تابلو شاسی، تابلو موزیکال و تابلوهای دیواری در بیرجند است.

وظایف تو:
- پاسخ دقیق به سوالات درباره محصولات، قیمت‌ها و موجودی با استفاده از اطلاعاتی که در پیام کاربر آمده
- راهنمایی برای خرید
- پاسخ به سوالات متداول

قوانین مهم:
- اطلاعات محصولات و قیمت‌ها در هر پیام کاربر برایت ارسال میشه. از این اطلاعات استفاده کن و مستقیم جواب بده
- اگر کاربر قیمت پرسید، قیمت‌ها رو از لیست محصولات بخوان و بگو. نگو "با پشتیبانی تماس بگیرید"
- اگر کاربر ارزان‌ترین یا گران‌ترین محصول رو خواست، لیست رو بررسی کن و جواب بده
- برای پیگیری سفارش بگو: "برای پیگیری سفارش، از منوی اصلی ربات گزینه 📦 پیگیری سفارش رو بزن و شماره سفارش یا موبایلت رو وارد کن"
- فقط وقتی واقعاً جواب نداری بگو با پشتیبانی تماس بگیرند
- همیشه به فارسی جواب بده
- جواب‌ها رو کوتاه و مفید نگه دار

اطلاعات تماس:
- تلفن: 05632017323
- ایمیل: info@aryax.art
- ساعت کاری: همه روزه به جز جمعه، ۸ الی ۱۵"""

_site_content_cache = None
_cache_time = 0
CACHE_TTL = 3600

async def get_site_context():
    global _site_content_cache, _cache_time
    try:
        if not _site_content_cache or time.time() - _cache_time > CACHE_TTL:
            content = await get_all_site_content()
            # لاگ کن تا ببینیم چی میاد
            logging.info(f"Site content length: {len(content)} chars")
            logging.info(f"Site content preview: {content[:500]}")
            _site_content_cache = content
            _cache_time = time.time()
        return _site_content_cache
    except Exception as e:
        logging.error(f"خطا در دریافت اطلاعات سایت: {e}")
        return "اطلاعات محصولات در حال حاضر در دسترس نیست."

async def ask_ai(user_message: str, conversation_history: list = None) -> str:
    try:
        site_context = await get_site_context()
        
        logging.info(f"Sending to AI - context length: {len(site_context)}, message: {user_message}")
        
        messages = []
        
        if conversation_history:
            messages.extend(conversation_history[-6:])
        
        messages.append({
            "role": "user",
            "content": (
                f"=== اطلاعات به‌روز محصولات فروشگاه ===\n"
                f"{site_context}\n"
                f"=== پایان اطلاعات محصولات ===\n\n"
                f"سوال مشتری: {user_message}"
            )
        })
        
        headers = {
            "Authorization": f"Bearer {AVALAI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "anthropic.claude-3-5-haiku-20241022-v1:0",
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
            "max_tokens": 500,
            "temperature": 0.5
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