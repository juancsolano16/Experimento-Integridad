import re, json
from django.http import JsonResponse

SQL_PATTERNS = [
    r"(\b)(SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|EXEC|UNION|TRUNCATE)(\b)",
    r"(--|#|/\*|\*/)",
    r"(\bOR\b\s+\d+\s*=\s*\d+)",
    r"(\bAND\b\s+\d+\s*=\s*\d+)",
    r"(SLEEP\s*\(|BENCHMARK\s*\(|WAITFOR\s+DELAY)",
]

COMPILED = [re.compile(p, re.IGNORECASE) for p in SQL_PATTERNS]

def contains_sql_injection(value):
    text = str(value)
    return any(pattern.search(text) for pattern in COMPILED)

def scan_dict(data):
    for key, value in data.items():
        if contains_sql_injection(key) or contains_sql_injection(str(value)):
            return True
    return False

class SQLInjectionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                body = json.loads(request.body)
                if isinstance(body, dict) and scan_dict(body):
                    return JsonResponse({"error": "Solicitud bloqueada", "reason": "SQL_INJECTION_DETECTED"}, status=400)
            except Exception:
                pass
        return self.get_response(request)
