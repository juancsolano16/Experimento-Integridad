import requests
from jose import jwt
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from functools import wraps

_jwks_cache = None


def get_token_from_header(request):
    auth = request.META.get("HTTP_AUTHORIZATION", "")
    if auth.startswith("Bearer "):
        return auth.split(" ")[1]
    return None


def get_auth0_public_key(token):
    global _jwks_cache
    if _jwks_cache is None:
        url = f"https://{settings.AUTH0_DOMAIN}/.well-known/jwks.json"
        _jwks_cache = requests.get(url).json()
    unverified_header = jwt.get_unverified_header(token)
    for key in _jwks_cache["keys"]:
        if key["kid"] == unverified_header["kid"]:
            return key
    raise Exception("Llave publica no encontrada")


def decode_token(token):
    key = get_auth0_public_key(token)
    return jwt.decode(
        token, key,
        algorithms=settings.AUTH0_ALGORITHMS,
        audience=settings.AUTH0_API_AUDIENCE,
        issuer=f"https://{settings.AUTH0_DOMAIN}/",
    )


def get_management_token():
    """Token de Management API cacheado por 23h (duran 24h)."""
    mgmt_token = cache.get("auth0_mgmt_token")
    if mgmt_token:
        return mgmt_token

    url = f"https://{settings.AUTH0_DOMAIN}/oauth/token"
    payload = {
        "client_id": settings.AUTH0_CLIENT_ID,
        "client_secret": settings.AUTH0_CLIENT_SECRET,
        "audience": f"https://{settings.AUTH0_DOMAIN}/api/v2/",
        "grant_type": "client_credentials",
    }
    response = requests.post(url, json=payload)
    mgmt_token = response.json().get("access_token")
    if mgmt_token:
        cache.set("auth0_mgmt_token", mgmt_token, 60 * 60 * 23)
    return mgmt_token


def get_user_roles(user_id):
    """Roles del usuario cacheados por 5 minutos."""
    cache_key = f"auth0_roles_{user_id}"
    roles = cache.get(cache_key)
    if roles is not None:
        return roles

    mgmt_token = get_management_token()
    url = f"https://{settings.AUTH0_DOMAIN}/api/v2/users/{user_id}/roles"
    headers = {"Authorization": f"Bearer {mgmt_token}"}
    response = requests.get(url, headers=headers)
    data = response.json()
    roles = [r["name"] for r in data] if isinstance(data, list) else []

    if roles:
        cache.set(cache_key, roles, 60 * 5)
    return roles


def require_auth(f):
    @wraps(f)
    def decorated(request, *args, **kwargs):
        token = get_token_from_header(request)
        if not token:
            return JsonResponse({"error": "Token no proporcionado"}, status=401)
        try:
            payload = decode_token(token)
            request.user_payload = payload
            request.user_roles = get_user_roles(payload.get("sub"))
        except Exception as e:
            return JsonResponse({"error": "Token invalido", "detail": str(e)}, status=401)
        return f(request, *args, **kwargs)
    return decorated


def require_role(role):
    def decorator(f):
        @wraps(f)
        def decorated(request, *args, **kwargs):
            token = get_token_from_header(request)
            if not token:
                return JsonResponse({"error": "Token no proporcionado"}, status=401)
            try:
                payload = decode_token(token)
                roles = get_user_roles(payload.get("sub"))
                if role not in roles:
                    return JsonResponse(
                        {"error": f"Requiere rol: {role}", "roles_actuales": roles},
                        status=403,
                    )
                request.user_payload = payload
                request.user_roles = roles
            except Exception as e:
                return JsonResponse({"error": "Token invalido", "detail": str(e)}, status=401)
            return f(request, *args, **kwargs)
        return decorated
    return decorator
