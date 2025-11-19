import json
import subprocess
import os
from datetime import datetime, UTC
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GLOBAL_ACCOUNT_SUBDOMAIN = os.getenv("GLOBAL_ACCOUNT_SUBDOMAIN")
BTP_USERNAME = os.getenv("BTP_USERNAME")
BTP_PASSWORD = os.getenv("BTP_PASSWORD")
BTP_LOGIN_URL = "https://cli.btp.cloud.sap"
AUDITLOG_SERVICE_OFFERING_ID = "d25840ed-e607-43cc-8dea-5c5e25ce6135"
AUDITLOG_SERVICE_OFFERING_NAME = "auditlog-management"
AUDITLOG_SERVICE_PLAN = "default"
AUDITLOG_SERVICE_INSTANCE = os.getenv("AUDITLOG_SERVICE_INSTANCE")
AUDITLOG_SERVICE_BINDING_PREFIX = os.getenv("AUDITLOG_SERVICE_BINDING_PREFIX")
BTP_CLI_PATH = os.getenv("BTP_CLI_PATH")
FILE_PATH = os.getenv("FILE_PATH", "output.json")

# Define boilterplate output template
output = {"subaccounts": []}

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
        print(f"⚠️  Non-JSON output from: btp {' '.join(args)}\n{stdout}")
        return {}

# Login to BTP CLI
print("🔐 Logging into BTP...")
login = run_btp(["login", "--user", BTP_USERNAME, "--password", BTP_PASSWORD, "--subdomain", GLOBAL_ACCOUNT_SUBDOMAIN, "--url", BTP_LOGIN_URL])

# List subaccounts
print("📋 Fetching subaccounts...")
subs = run_btp(["list", "accounts/subaccount", "--global-account", GLOBAL_ACCOUNT_SUBDOMAIN])
if not subs or "value" not in subs:
    raise SystemExit("❌ Failed to list subaccounts. Check your login or permissions.")

for i, sub in enumerate(subs["value"], start=1):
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

    # Find Audit Log Management instance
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
                    print(f"✅ Found Audit Log Management instance: {auditlog_service_instance_name}")
                    break
            except subprocess.CalledProcessError:
                continue

    # OPTIONAL: Create instance if not found
    # Uncomment the following block if we want to auto-create the service instance when missing
    """   
    if not auditlog_service_instance_id:
        print("⚠️   No Audit Log Management instance found. Creating one...")
        create_instance = run_btp([
            "create", "services/instance",
            "--subaccount", sub_id,
            "--offering-name", AUDITLOG_SERVICE_OFFERING_NAME,
            "--plan-name", AUDITLOG_SERVICE_PLAN,
            "--name", AUDITLOG_SERVICE_INSTANCE
        ])
        auditlog_service_instance_id = create_instance.get("id")
        auditlog_service_instance_name = create_instance.get("name", "auditlog-instance")
        print(f"✅ Created Audit Log Management instance: {auditlog_service_instance_name}")
    """

    if not auditlog_service_instance_id:
        print("⚠️   No Audit Log Management instance found. Skipping.")
        continue

     # Create binding with timestamp suffix
    auditlog_service_binding_name = f"{AUDITLOG_SERVICE_BINDING_PREFIX}-{datetime.now(UTC).strftime('%Y%m%d%H%M')}"
    print(f"➕ Creating service binding: {auditlog_service_binding_name}")
    create_binding = run_btp(["create", "services/binding", "--subaccount", sub_id, "--service-instance", auditlog_service_instance_id, "--name", auditlog_service_binding_name])
    auditlog_service_binding_id = create_binding.get("id")

    if not auditlog_service_binding_id:
        print("❌ Failed to create new binding.")
        continue

    # Get service binding credentials
    binding_data = run_btp(["get", "services/binding", "--subaccount", sub_id, "--id", auditlog_service_binding_id])
    credentials = binding_data.get("credentials", {})
    print(f"✅ Service binding created and credentials fetched.")

    # Append to output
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
