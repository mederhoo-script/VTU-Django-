import httpx
from .crypto import decrypt_secret
from .models import PlatformConfiguration
class MederSubAPIError(Exception): pass
def get_configuration():
    return PlatformConfiguration.objects.filter(is_active=True).first()
def get_public_catalog():
    config=get_configuration()
    base=(config.api_base_url if config else "https://medersub.vercel.app/api/v1").rstrip("/")
    try:
        response=httpx.get(f"{base}/services",headers={"Accept":"application/json"},timeout=httpx.Timeout(30.0,connect=8.0))
        response.raise_for_status()
        payload=response.json()
        if payload.get("status")!="success" or not isinstance(payload.get("data"),dict):
            raise MederSubAPIError(payload.get("message","MederSub returned an invalid catalogue response."))
        return payload
    except httpx.HTTPStatusError as exc:
        raise MederSubAPIError(f"MederSub v1 catalogue returned HTTP {exc.response.status_code}.") from exc
    except (httpx.HTTPError,ValueError) as exc:
        raise MederSubAPIError("Unable to load the MederSub v1 catalogue right now.") from exc
def request_v1(method,path,*,params=None,json=None):
    config=get_configuration()
    if not config or not config.encrypted_api_key: raise MederSubAPIError("MederSub v1 API key has not been configured.")
    token=decrypt_secret(config.encrypted_api_key)
    try:
        response=httpx.request(method,f"{config.api_base_url.rstrip('/')}/{path.lstrip('/')}",params=params,json=json,headers={"Authorization":f"Token {token}","Accept":"application/json"},timeout=httpx.Timeout(25.0,connect=8.0))
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        try: detail=exc.response.json().get("message")
        except ValueError: detail=None
        raise MederSubAPIError(detail or f"MederSub v1 returned HTTP {exc.response.status_code}.") from exc
    except (httpx.HTTPError,ValueError) as exc:
        raise MederSubAPIError("Unable to reach MederSub v1. Please try again later.") from exc
