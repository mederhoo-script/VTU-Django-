import httpx
from .crypto import decrypt_secret
from .models import PlatformConfiguration
class MederSubAPIError(Exception): pass
def get_configuration(): return PlatformConfiguration.objects.filter(is_active=True).first()
def request_v1(method,path,*,params=None,json=None):
    config=get_configuration()
    if not config or not config.encrypted_api_key: raise MederSubAPIError("MederSub v1 API key has not been configured.")
    token=decrypt_secret(config.encrypted_api_key)
    try:
        response=httpx.request(method,f"{config.api_base_url.rstrip('/')}/{path.lstrip('/')}",params=params,json=json,headers={"Authorization":f"Token {token}","Accept":"application/json"},timeout=httpx.Timeout(20.0,connect=8.0))
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc: raise MederSubAPIError(f"MederSub v1 returned HTTP {exc.response.status_code}.") from exc
    except (httpx.HTTPError,ValueError) as exc: raise MederSubAPIError("Unable to reach MederSub v1. Please try again later.") from exc
