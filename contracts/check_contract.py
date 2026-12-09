"""Periksa openapi.yaml: struktur OpenAPI 3.1, contoh vs skema, kelengkapan x-priority/x-roles,
kesesuaian dengan 02 (skema payload) dan 03 (enum)."""
import datetime
import json
import re
import sys

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename

path = sys.argv[1]
fails = 0


def fail(msg):
    global fails
    fails += 1
    print("GAGAL:", msg)


# 0. tidak ada tanggal/waktu yang terbaca sebagai objek (lupa tanda kutip)
raw = yaml.safe_load(open(path, encoding="utf-8"))


def scan(node, where="$"):
    if isinstance(node, (datetime.date, datetime.datetime)):
        fail(f"nilai tanggal tanpa kutip di {where}")
    elif isinstance(node, dict):
        for k, v in node.items():
            scan(v, f"{where}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            scan(v, f"{where}[{i}]")


scan(raw)

# 1. struktur OpenAPI 3.1
spec_dict, _ = read_from_filename(path)
try:
    validate(spec_dict)
    print("OK  struktur OpenAPI 3.1 sah")
except Exception as e:  # noqa: BLE001
    fail(f"struktur: {str(e)[:400]}")

spec = raw
components = spec["components"]


def resolve(node):
    while isinstance(node, dict) and "$ref" in node and len(node) == 1:
        parts = node["$ref"].lstrip("#/").split("/")
        node = spec
        for p in parts:
            node = node[p]
    return node


def check_example(schema, value, where):
    root = {"components": components, "allOf": [schema]}
    v = Draft202012Validator(root, format_checker=FormatChecker())
    errs = sorted(v.iter_errors(value), key=lambda e: list(e.path))
    for e in errs[:3]:
        fail(f"{where}: {'/'.join(map(str, e.path))}: {e.message[:200]}")
    return not errs


# 2. contoh vs skema
n_examples = 0
METHODS = {"get", "post", "put", "patch", "delete"}
op_ids = set()
for p, item in spec["paths"].items():
    for m, op in item.items():
        if m not in METHODS:
            continue
        where = f"{m.upper()} {p}"
        oid = op.get("operationId")
        if not oid or oid in op_ids:
            fail(f"{where}: operationId kosong/ganda")
        op_ids.add(oid)
        if op.get("x-priority") not in ("P0", "P1"):
            fail(f"{where}: x-priority tidak ada")
        if not op.get("x-roles"):
            fail(f"{where}: x-roles tidak ada")
        bodies = []
        if "requestBody" in op:
            bodies.append(("request", resolve(op["requestBody"])))
        for code, resp in op.get("responses", {}).items():
            bodies.append((f"response {code}", resolve(resp)))
        for label, body in bodies:
            for ctype, media in (body.get("content") or {}).items():
                if "schema" not in media:
                    continue
                exs = []
                if "example" in media:
                    exs.append(("example", media["example"]))
                for name, ex in (media.get("examples") or {}).items():
                    exs.append((name, resolve(ex)["value"]))
                for name, val in exs:
                    n_examples += 1
                    check_example(media["schema"], val, f"{where} {label} {ctype} [{name}]")
print(f"OK  {len(op_ids)} operasi; {n_examples} contoh diperiksa terhadap skemanya")

# 3. DevicePayload sama dengan skema di 02
doc02 = open(sys.argv[2], encoding="utf-8").read()
schema02 = json.loads(doc02.split("## 9. JSON Schema")[1].split("```json")[1].split("```")[0])
payload_cases = [
    json.loads(doc02.split("## 3. Contoh payload")[1].split("```json")[1].split("```")[0]),
    {"schema": 1, "device_id": "TRP-D01", "seq": 1, "sent_at": None, "time_ok": False, "via": "lora",
     "gateway_id": "GW1", "rssi": -90, "battery_mv": 3700, "readings": [{"sensor": "x", "kind": "water_column_cm", "value": 0}]},
    {"schema": 2, "device_id": "TRP-D01", "seq": 1, "sent_at": None, "time_ok": False, "via": "wifi",
     "gateway_id": None, "rssi": None, "battery_mv": None, "readings": []},
    {"schema": 1, "device_id": "bad", "seq": -1, "sent_at": None, "time_ok": True, "via": "bt",
     "gateway_id": None, "rssi": None, "battery_mv": None, "readings": [{"sensor": "ir1", "kind": "catch", "value": -1}], "extra": 1},
]
oas_v = Draft202012Validator({"components": components, "$ref": "#/components/schemas/DevicePayload"}, format_checker=FormatChecker())
s02_v = Draft202012Validator(schema02, format_checker=FormatChecker())
for i, c in enumerate(payload_cases):
    a, b = oas_v.is_valid(c), s02_v.is_valid(c)
    if a != b:
        fail(f"DevicePayload berbeda dengan 02 pada kasus {i}: kontrak={a}, 02={b}")
print("OK  DevicePayload sejalan dengan skema 02" if not fails else "")

# 3b. contracts/device-payload.schema.json (K41) sama persis dengan skema di 02 Bagian 9
from pathlib import Path  # noqa: E402
schema_file = Path(path).resolve().parent / "device-payload.schema.json"
if schema_file.exists():
    if json.loads(schema_file.read_text(encoding="utf-8")) != schema02:
        fail("contracts/device-payload.schema.json berbeda dengan 02 Bagian 9")
    else:
        print("OK  device-payload.schema.json sama dengan 02 Bagian 9")
else:
    fail("contracts/device-payload.schema.json tidak ada (K41)")

# 4. enum sejalan dengan 03
doc03 = open(sys.argv[3], encoding="utf-8").read()


def enum03(label):
    line = next(l for l in doc03.splitlines() if l.startswith(f"| {label} |"))
    return re.findall(r"`([a-z_0-9]+)`", line)


pairs = {
    "AlertType": enum03("type"),
    "Role": enum03("role"),
    "ActionType": enum03("action_type"),
}
for name, vals in pairs.items():
    got = components["schemas"][name]["enum"]
    if set(got) != set(vals):
        fail(f"enum {name} berbeda dengan 03: kontrak={got}, 03={vals}")
settings03 = re.findall(r"^\| ([a-z_]+) \| (?:integer|numeric|boolean)", doc03.split("### cooperative_settings")[1].split("### users")[0], re.M)
settings_oas = set(components["schemas"]["Settings"]["properties"]) - {"effective_report_interval_s"}
if set(settings03) != settings_oas:
    fail(f"Settings berbeda dengan 03: hanya di 03={set(settings03) - settings_oas}, hanya di kontrak={settings_oas - set(settings03)}")
print(f"OK  enum dan pengaturan sejalan dengan 03" if fails == 0 else f"\n{fails} masalah")
sys.exit(1 if fails else 0)
