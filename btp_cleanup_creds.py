import json
import subprocess
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GLOBAL_ACCOUNT_SUBDOMAIN = os.getenv("GLOBAL_ACCOUNT_SUBDOMAIN")
BTP_USERNAME = os.getenv("BTP_USERNAME")
BTP_PASSWORD = os.getenv("BTP_PASSWORD")
BTP_LOGIN_URL = "https://cli.btp.cloud.sap"
AUDITLOG_SERVICE_OFFERING_ID = "d25840ed-e607-43cc-8dea-5c5e25ce6135"
AUDITLOG_SERVICE_BINDING_PREFIX = os.getenv("AUDITLOG_SERVICE_BINDING_PREFIX")
BTP_CLI_PATH = os.getenv("BTP_CLI_PATH")
FILE_PATH = os.getenv("FILE_PATH", "cleanup_output.json")

# Helper to run BTP CLI
def run_btp(args):
    result = subprocess.run([BTP_CLI_PATH, "--format", "json"] + args, capture_output=True, text=True, check=True)
    stdout = result.stdout.strip()
    if not stdout:
        return {}
    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        print(f"⚠️ Non-JSON output from: btp {' '.join(args)}{stdout}")
        return {}

# Login
print("🔐 Logging into BTP...")
run_btp(["login", "--user", BTP_USERNAME, "--password", BTP_PASSWORD, "--subdomain", GLOBAL_ACCOUNT_SUBDOMAIN, "--url", BTP_LOGIN_URL])

# Output template
output = {"subaccounts": []}

# List subaccounts
print("📋 Fetching subaccounts...")
subs = run_btp(["list", "accounts/subaccount", "--global-account", GLOBAL_ACCOUNT_SUBDOMAIN])
if not subs or "value" not in subs:
    raise SystemExit("❌ Failed to list subaccounts.")

for i, sub in enumerate(subs["value"], start=1):
    sub_id = sub["guid"]
    sub_name = sub.get("displayName", f"sub{i}")
    print(f"\n➡️  Processing subaccount: {sub_name} ({sub_id})")

    # Find Audit Log Management instance
    instances = run_btp(["list", "services/instance", "--subaccount", sub_id])
    auditlog_instance_id = None
    if instances:
        for inst in instances:
            plan_id = inst.get("service_plan_id")
            if not plan_id:
                continue
            plan = run_btp(["get", "services/plan", "--id", plan_id, "--subaccount", sub_id])
            if plan.get("service_offering_id") == AUDITLOG_SERVICE_OFFERING_ID:
                auditlog_instance_id = inst["id"]
                break

    if not auditlog_instance_id:
        print("⚠️ No Audit Log Management instance found. Skipping.")
        continue

    # List all bindings for this instance
    bindings = run_btp(["list", "services/binding", "--subaccount", sub_id])
    auditlog_bindings = [
        b for b in bindings
        if b.get("service_instance_id") == auditlog_instance_id
        # Only get the bindings which follows the naming convention
        and b.get("name", "").startswith(AUDITLOG_SERVICE_BINDING_PREFIX)
    ]

    if len(auditlog_bindings) <= 1:
        print("ℹ️    Only one or no binding found. Nothing to delete.")
        continue

    # Sort by created_at property
    def parse_created_at(binding):
        ts = binding.get("created_at")
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else datetime.min
        except ValueError:
            return datetime.min

    auditlog_bindings.sort(key=parse_created_at, reverse=True)
    newest = auditlog_bindings[0]
    old_bindings = auditlog_bindings[1:]

    print(f"✅ Keeping newest binding: {newest['name']} (created_at: {newest.get('created_at')})")

    deleted = []
    for old in old_bindings:
        print(f"🗑️  Deleting old binding: {old['name']} (created_at: {old.get('created_at')})")
        run_btp(["delete", "services/binding", "--subaccount", sub_id, "--id", old["id"]
                 # Non-interactively confirm deletion
                 , "--confirm"
                 ])
        deleted.append(old["name"])

    output["subaccounts"].append({
        "subaccount_id": sub_id,
        "subaccount_name": sub_name,
        "kept_binding": newest["name"],
        "deleted_bindings": deleted
    })

# Write output
with open(FILE_PATH, "w") as f:
    json.dump(output, f, indent=2)
print(f"✅ Cleanup results written to {FILE_PATH}")
