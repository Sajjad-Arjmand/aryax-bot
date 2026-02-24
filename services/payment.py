import aiohttp
from config import ZIBAL_MERCHANT, CALLBACK_URL

ZIBAL_REQUEST_URL = "https://gateway.zibal.ir/v1/request"
ZIBAL_VERIFY_URL  = "https://gateway.zibal.ir/v1/verify"
ZIBAL_GATE_URL    = "https://gateway.zibal.ir/start/"

async def request_payment(amount_toman: int, description: str, mobile: str = "", order_id: int = None):
    """
    درخواست پرداخت به زیبال
    amount_toman: مبلغ به تومان — داخل زیبال به ریال تبدیل میشه
    """
    callback = f"{CALLBACK_URL}/payment/verify?order_id={order_id}"

    payload = {
        "merchant": ZIBAL_MERCHANT,
        "amount": amount_toman * 10,   # تومان ← ریال
        "callbackUrl": callback,
        "description": description,
        "orderId": str(order_id),
        "mobile": mobile,
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(ZIBAL_REQUEST_URL, json=payload) as r:
            data = await r.json()
            if data.get("result") == 100:
                track_id = data["trackId"]
                payment_url = f"{ZIBAL_GATE_URL}{track_id}"
                return {"success": True, "url": payment_url, "track_id": track_id}
            else:
                code = data.get("result", "?")
                error = _zibal_error(code)
                return {"success": False, "error": error}

async def verify_payment(track_id: str, amount_toman: int):
    payload = {
        "merchant": ZIBAL_MERCHANT,
        "trackId": track_id,
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(ZIBAL_VERIFY_URL, json=payload) as r:
            data = await r.json()
            result = data.get("result")
            if result in [100, 201]:   # 201 یعنی قبلاً تأیید شده
                ref_number = data.get("refNumber", "")
                return {"success": True, "ref_id": ref_number}
            else:
                return {"success": False, "error": _zibal_error(result)}

def _zibal_error(code):
    errors = {
        102: "merchant یافت نشد",
        103: "merchant غیرفعال است",
        104: "merchant نامعتبر است",
        105: "مبلغ باید بیشتر از ۱۰۰۰ ریال باشد",
        106: "callbackUrl نامعتبر است",
        113: "مبلغ تراکنش با مبلغ پرداخت شده مطابقت ندارد",
        201: "قبلاً تأیید شده",
        202: "سفارش پرداخت نشده یا ناموفق است",
        203: "trackId نامعتبر است",
    }
    return errors.get(code, f"خطای ناشناخته (کد {code})")
