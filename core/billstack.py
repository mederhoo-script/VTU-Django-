import httpx

from .crypto import decrypt_secret
from .models import PlatformConfiguration

BILLSTACK_API_BASE = "https://api.billstack.co/v2/thirdparty"
SUPPORTED_BANKS = ("PROVIDUS", "9PSB", "SAFEHAVEN", "BANKLY", "PALMPAY")


class BillStackError(Exception):
    pass


def _api_key(config):
    if not config.encrypted_billstack_api_key:
        raise BillStackError("BillStack API key has not been configured by the business owner.")
    try:
        return decrypt_secret(config.encrypted_billstack_api_key)
    except RuntimeError as exc:
        raise BillStackError("BillStack API key cannot be decrypted. Check the owner encryption code.") from exc


def billstack_request(config, path, payload):
    try:
        response = httpx.post(
            f"{BILLSTACK_API_BASE}/{path.lstrip('/')}",
            json=payload,
            headers={
                "Authorization": f"Bearer {_api_key(config)}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(30.0, connect=8.0),
        )
        response.raise_for_status()
        result = response.json()
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("message")
        except ValueError:
            detail = None
        raise BillStackError(detail or f"BillStack returned HTTP {exc.response.status_code}.") from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise BillStackError("Unable to reach BillStack. Please try again later.") from exc
    if result.get("status") is False:
        raise BillStackError(result.get("message") or "BillStack could not complete the request.")
    return result


def find_remote_account(config, merchant_reference, bank):
    page = 1
    total_pages = 1
    while page <= min(total_pages, 30):
        response = billstack_request(config, "listVirtualAccounts/", {"page": page, "pageSize": 100})
        records = response.get("data") if isinstance(response.get("data"), list) else []
        try:
            total_pages = max(1, min(int(response.get("meta", {}).get("totalPages", 1)), 30))
        except (TypeError, ValueError):
            total_pages = 1
        for record in records:
            if str(record.get("merchant_reference") or "") != merchant_reference:
                continue
            accounts = record.get("account") if isinstance(record.get("account"), list) else []
            for account in accounts:
                bank_id = str(account.get("bank_id") or "").strip().upper()
                if (not bank_id or bank_id == bank) and account.get("account_number"):
                    return account, record
        if not records or (len(records) < 100 and page >= total_pages):
            break
        page += 1
    return None, None


def provision_virtual_account(config, user, phone_number, bank):
    bank = str(bank or "").strip().upper()
    if bank not in SUPPORTED_BANKS:
        raise BillStackError("Select a supported BillStack bank.")
    if bank == "PALMPAY":
        raise BillStackError("PalmPay account creation requires a separate BVN verification step, which is not enabled in this installation.")
    if not user.email:
        raise BillStackError("Add an email address to your profile before creating a virtual account.")
    phone = "".join(char for char in str(phone_number or "") if char.isdigit())
    if phone.startswith("234") and len(phone) == 13:
        phone = "0" + phone[3:]
    elif len(phone) == 10:
        phone = "0" + phone
    if len(phone) != 11 or not phone.startswith("0"):
        raise BillStackError("Add a valid 11-digit Nigerian phone number to your profile.")
    merchant_reference = f"vtu-{user.pk}-{bank.lower()}"
    from .models import BillStackVirtualAccount
    existing = BillStackVirtualAccount.objects.filter(merchant_reference=merchant_reference).first()
    if existing:
        return existing

    account, remote_record = find_remote_account(config, merchant_reference, bank)
    response = None
    if account is None:
        names = [part for part in f"{user.first_name} {user.last_name}".split() if part]
        first_name = names[0] if names else user.username
        last_name = " ".join(names[1:]) or user.username
        response = billstack_request(config, "generateVirtualAccount/", {
            "reference": merchant_reference,
            "email": user.email,
            "phone": phone,
            "firstName": first_name,
            "lastName": last_name,
            "bank": bank,
        })
        account_list = (response.get("data") or {}).get("account") or []
        account = account_list[0] if account_list else None
    if not account or not all(account.get(key) for key in ("account_number", "account_name", "bank_name")):
        raise BillStackError("BillStack did not return complete virtual account details.")

    defaults = {
        "user": user,
        "account_number": str(account["account_number"]),
        "account_name": str(account["account_name"]),
        "bank_name": str(account["bank_name"]),
        "bank_code": bank,
        "status": BillStackVirtualAccount.Status.ACTIVE,
        "raw_response": response or {"recovered_from_billstack_list": True, "record": remote_record},
    }
    try:
        saved, _ = BillStackVirtualAccount.objects.get_or_create(
            merchant_reference=merchant_reference,
            defaults=defaults,
        )
    except Exception as exc:
        # If the remote call succeeded but local persistence raced, recover the saved row.
        saved = BillStackVirtualAccount.objects.filter(merchant_reference=merchant_reference).first()
        if not saved:
            raise BillStackError("BillStack created the account but it could not be saved locally. Contact support before retrying.") from exc
    return saved
