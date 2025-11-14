import json
import subprocess
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configuration
GLOBAL_ACCOUNT_SUBDOMAIN = os.getenv("GLOBAL_ACCOUNT_SUBDOMAIN")
BTP_USERNAME = os.getenv("BTP_USERNAME")
BTP_PASSWORD = os.getenv("BTP_PASSWORD")
BTP_LOGIN_URL = "https://cli.btp.cloud.sap"
AUDITLOG_SERVICE_OFFERING_ID = "d25840ed-e607-43cc-8dea-5c5e25ce6135"
BTP_CLI_PATH = os.getenv("BTP_CLI_PATH")
FILE_PATH = os.getenv("FILE_PATH")

# Define boilterplate output template
output = {
    "globalaccount_subdomain": GLOBAL_ACCOUNT_SUBDOMAIN,
    "btp_username": BTP_USERNAME,
    "btp_password": BTP_PASSWORD,
    "subaccounts": []
}

# Helper function to run BTP CLI
def run_btp(args):
    result = subprocess.run(
        [BTP_CLI_PATH, "--format", "json"] + args,
        capture_output=True,
        text=True,
        check=True
    )
    stdout = result.stdout.strip()
    if not stdout:
        return {}
    try:
        return json.loads(stdout)
    except json.JSONDecodeError:
        print(f"⚠️ Non-JSON output from: btp {' '.join(args)}\n{stdout}")
        return {}

# Login to BTP CLI
login = run_btp(["login", "--user", BTP_USERNAME, "--password", BTP_PASSWORD, "--subdomain", GLOBAL_ACCOUNT_SUBDOMAIN, "--url", BTP_LOGIN_URL])

# List Sub-accounts
print("📋 Fetching subaccounts...")
subaccounts_data = run_btp(["list", "accounts/subaccount", "--global-account", GLOBAL_ACCOUNT_SUBDOMAIN])
if not subaccounts_data or "value" not in subaccounts_data:
    raise SystemExit("❌ Failed to list subaccounts. Check your login or permissions.")

for i, sub in enumerate(subaccounts_data["value"], start=1):
    sub_id = sub["guid"]
    sub_name = sub.get("displayName", f"sub{i}")
    sub_domain = sub.get("subdomain", f"sub{i}")
    print(f"\n🔍 Checking sub-account: {sub_name} (ID: {sub_id})")

    # Reset for each sub-account
    auditlog_service_instance_name = None
    auditlog_service_binding_name = None
    auditlog_service_instance_id = None
    auditlog_service_binding_id = None
    credentials = {}

    # List service instances in the sub-account
    instances = run_btp(["list", "services/instance", "--subaccount", sub_id])
    if instances:
        for inst in instances:
            # Check if Audit Log Management Service is already enabled
            plan_id = inst.get("service_plan_id")
            if not plan_id:
                continue
            try:
                plan = run_btp(["get", "services/plan", "--id", plan_id, "--subaccount", sub_id])
                if plan.get("service_offering_id") == AUDITLOG_SERVICE_OFFERING_ID:
                    auditlog_service_instance_id = inst["id"]
                    auditlog_service_instance_name = inst["name"]
                    print(f"✅ Audit Log Management service instance found: {auditlog_service_instance_name}")
                    break
            except subprocess.CalledProcessError:
                continue

    # List service bindings in the service instance
    if auditlog_service_instance_id:
        bindings = run_btp(["list", "services/binding", "--subaccount", sub_id])
        if bindings:
            for binding in bindings:
                # Check if Audit Log Management Service Binding already exists
                if binding.get("service_instance_id") == auditlog_service_instance_id:
                    auditlog_service_binding_id = binding["id"]
                    auditlog_service_binding_name = binding['name']
                    print(f"✅ Audit Log Management service binding found: {auditlog_service_binding_name}")
                    break

    # Output service binding credentials
    if auditlog_service_binding_id:
        binding_data = run_btp([
            "get", "services/binding", "--subaccount", sub_id, "--id", auditlog_service_binding_id
        ])
        credentials = binding_data.get("credentials", {})

    # Build output
    output["subaccounts"].append({
        "subaccount_id": sub_id,
        "subaccount_name": sub_name,
        "subaccount_subdomain": sub_domain,
        "auditlog_service_instance_name": auditlog_service_instance_name,
        "auditlog_service_instance_id": auditlog_service_instance_id,
        "auditlog_service_binding_name": auditlog_service_binding_name,
        "auditlog_service_binding_id": auditlog_service_binding_id,
        "auditlog_service_credentials": credentials
    })

# Write output
with open(FILE_PATH, "w") as f:
    json.dump(output, f, indent=2)
print(f"\n✅ Output written successfully at ./{FILE_PATH}")
