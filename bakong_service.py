import os
from dotenv import load_dotenv
from bakong_khqr import KHQR


def get_bakong_config(default_store_name="TechNova"):
    """Load Bakong KHQR configuration from environment / .env."""
    load_dotenv(override=True)
    token = (os.getenv("BAKONG_TOKEN") or "").strip() or None
    base_url = (os.getenv("BAKONG_BASE_URL") or "").strip() or None
    account_id = (os.getenv("BAKONG_ACCOUNT_ID") or "").strip()
    merchant_name = (
        os.getenv("BAKONG_MERCHANT_NAME") or default_store_name or "TechNova"
    ).strip()[:25]
    merchant_city = (os.getenv("BAKONG_MERCHANT_CITY") or "Phnom Penh").strip()[:15]
    currency = (os.getenv("BAKONG_CURRENCY") or "USD").strip().upper()
    if currency not in ("USD", "KHR"):
        currency = "USD"
    phone_number = (os.getenv("BAKONG_PHONE_NUMBER") or "").strip() or None
    try:
        khr_rate = float(os.getenv("BAKONG_KHR_RATE") or 4100)
    except ValueError:
        khr_rate = 4100.0

    return {
        "token": token,
        "base_url": base_url,
        "account_id": account_id,
        "merchant_name": merchant_name,
        "merchant_city": merchant_city,
        "currency": currency,
        "phone_number": phone_number,
        "khr_rate": khr_rate,
    }


def generate_khqr_payment(amount_usd, bill_number, store_name=None):
    """
    Generate a dynamic Bakong KHQR payload, MD5 hash, and styled PNG data URI.

    Returns a dictionary with keys:
      - configured (bool): True if dynamic KHQR was generated
      - can_verify (bool): True if BAKONG_TOKEN is set for live payment verification
      - qr (str | None): Raw EMVCo KHQR string
      - md5 (str | None): 32-char MD5 transaction hash
      - qr_image (str | None): data:image/png;base64,... image URI
      - amount (float | int): Charged amount in configured currency
      - currency (str): 'USD' or 'KHR'
      - bill_number (str)
      - merchant_name (str)
      - account_id (str)
      - error (str | None)
    """
    cfg = get_bakong_config(default_store_name=store_name or "TechNova")

    # Local QR generation requires account_id (unless using a Relay/Gateway base_url)
    if not cfg["account_id"] and not cfg["base_url"]:
        return {
            "configured": False,
            "can_verify": bool(cfg["token"]),
            "qr": None,
            "md5": None,
            "qr_image": None,
            "amount": round(float(amount_usd or 0), 2),
            "currency": cfg["currency"],
            "bill_number": bill_number,
            "merchant_name": cfg["merchant_name"],
            "account_id": "",
            "error": "Set BAKONG_ACCOUNT_ID in .env to enable dynamic KHQR generation.",
        }

    try:
        raw_amount = float(amount_usd or 0)
        if cfg["currency"] == "KHR":
            charge_amount = max(100, int(round(raw_amount * cfg["khr_rate"])))
        else:
            charge_amount = round(raw_amount, 2)

        khqr = KHQR(bakong_token=cfg["token"], base_url=cfg["base_url"])

        qr_kwargs = {
            "amount": charge_amount,
            "currency": cfg["currency"],
            "merchant_name": cfg["merchant_name"],
            "merchant_city": cfg["merchant_city"],
            "store_label": cfg["merchant_name"][:25],
            "bill_number": str(bill_number)[:25],
            "static": charge_amount <= 0,
        }
        if cfg["account_id"]:
            qr_kwargs["account_id"] = cfg["account_id"]
        if cfg["phone_number"]:
            qr_kwargs["phone_number"] = cfg["phone_number"]

        res = khqr.create_qr(**qr_kwargs)
        qr_str = str(res.qr if hasattr(res, "qr") else res)
        md5_hash = res.md5 if hasattr(res, "md5") and res.md5 else khqr.generate_md5(qr_str)
        qr_img_uri = khqr.qr_image(qr_str, format="base64_uri")

        return {
            "configured": True,
            "can_verify": bool(cfg["token"]),
            "qr": qr_str,
            "md5": md5_hash,
            "qr_image": qr_img_uri,
            "amount": charge_amount,
            "currency": cfg["currency"],
            "bill_number": bill_number,
            "merchant_name": cfg["merchant_name"],
            "account_id": cfg["account_id"],
            "error": None,
        }
    except Exception as exc:
        return {
            "configured": False,
            "can_verify": bool(cfg["token"]),
            "qr": None,
            "md5": None,
            "qr_image": None,
            "amount": round(float(amount_usd or 0), 2),
            "currency": cfg["currency"],
            "bill_number": bill_number,
            "merchant_name": cfg["merchant_name"],
            "account_id": cfg["account_id"],
            "error": str(exc),
        }


def verify_khqr_payment(md5_hash):
    """
    Query Bakong Open API to check whether a KHQR transaction (by MD5) is PAID.

    Returns:
      {"configured": bool, "status": str, "paid": bool, "error": str | None}
    """
    if not md5_hash:
        return {
            "configured": False,
            "status": "INVALID",
            "paid": False,
            "error": "Missing KHQR MD5 hash.",
        }

    cfg = get_bakong_config()
    if not cfg["token"]:
        return {
            "configured": False,
            "status": "UNCONFIGURED",
            "paid": False,
            "error": "BAKONG_TOKEN is not set in .env.",
        }

    try:
        khqr = KHQR(bakong_token=cfg["token"], base_url=cfg["base_url"])
        status = khqr.check_payment(md5_hash)
        if isinstance(status, tuple):
            status = status[0]
        status_str = str(status or "UNPAID").upper()
        return {
            "configured": True,
            "status": status_str,
            "paid": status_str == "PAID",
            "error": None,
        }
    except Exception as exc:
        return {
            "configured": True,
            "status": "ERROR",
            "paid": False,
            "error": str(exc),
        }
