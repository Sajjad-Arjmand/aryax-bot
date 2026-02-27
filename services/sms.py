import aiohttp
import logging
from config import SMSIR_API_KEY, SMSIR_PATTERN_CODE

async def send_verification_code(phone: str, code: str) -> bool:
    if phone.startswith("0"):
        phone = "98" + phone[1:]
    elif phone.startswith("+"):
        phone = phone[1:]

    url = "https://api.sms.ir/v1/send/verify"
    headers = {
        "X-API-KEY": SMSIR_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    payload = {
        "mobile": phone,
        "templateId": SMSIR_PATTERN_CODE,
        "parameters": [
            {"name": "otp", "value": code}
        ]
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
                if r.status == 200 and data.get("status") == 1:
                    logging.info(f"SMS sent to {phone}")
                    return True
                else:
                    logging.error(f"SMS error: {data}")
                    return False
    except Exception as e:
        logging.error(f"SMS exception: {e}")
        return False