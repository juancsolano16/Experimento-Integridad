import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.dateparse import parse_datetime
from .models import CloudRecord, AuditLog
from .validator import validate_record
from .auth0 import require_role, require_auth

@csrf_exempt
@require_role("admin")
def ingest(request):
    if request.method != "POST":
        return JsonResponse({"error": "Metodo no permitido"}, status=405)
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"status": "error", "reason": "JSON invalido"}, status=400)
    is_valid, reason, checksum = validate_record(data)
    if is_valid:
        CloudRecord.objects.create(
            provider=data["provider"], service=data["service"],
            cost=data["cost"], currency=data["currency"],
            timestamp=parse_datetime(data["timestamp"]), checksum=checksum)
        AuditLog.objects.create(raw_data=data, status="ACCEPTED", reason="", checksum=checksum)
        return JsonResponse({"status": "ok", "checksum": checksum}, status=201)
    else:
        AuditLog.objects.create(raw_data=data, status="REJECTED", reason=reason, checksum="")
        return JsonResponse({"status": "rejected", "reason": reason}, status=422)

@require_auth
def integrity_stats(request):
    if request.method != "GET":
        return JsonResponse({"error": "Metodo no permitido"}, status=405)
    total = AuditLog.objects.count()
    accepted = AuditLog.objects.filter(status="ACCEPTED").count()
    rejected = AuditLog.objects.filter(status="REJECTED").count()
    pct = round((rejected / total * 100), 2) if total > 0 else 0.0
    return JsonResponse({"total_procesados": total, "aceptados": accepted,
        "rechazados": rejected, "pct_invalidos": pct,
        "asr_compliant": pct <= 5.0, "umbral_asr": "5.0%",
        "usuario": request.user_payload.get("sub"),
        "roles": request.user_roles})
