import hashlib, json

REQUIRED_FIELDS = ["provider", "service", "cost", "currency", "timestamp"]

def validate_schema(record):
    missing = [f for f in REQUIRED_FIELDS if f not in record]
    if missing:
        return False, "SCHEMA_ERROR: faltan campos " + str(missing)
    return True, "OK"

def validate_range(record):
    cost = record.get("cost")
    if not isinstance(cost, (int, float)):
        return False, "RANGE_ERROR: cost no es numerico"
    if not (0 <= cost <= 1000000):
        return False, "RANGE_ERROR: cost=" + str(cost) + " fuera de rango"
    return True, "OK"

def compute_checksum(record):
    raw = json.dumps(record, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()

def validate_record(record):
    ok, reason = validate_schema(record)
    if not ok:
        return False, reason, ""
    ok, reason = validate_range(record)
    if not ok:
        return False, reason, ""
    checksum = compute_checksum(record)
    return True, "OK", checksum
