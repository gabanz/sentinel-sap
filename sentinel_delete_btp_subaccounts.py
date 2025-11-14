import json
import requests
import sys
from azure.identity import DefaultAzureCredential, CredentialUnavailableError
from azure.core.exceptions import ClientAuthenticationError
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ----------------------------
# 🔧 General Configuration
# ----------------------------
FILE_PATH = os.getenv("FILE_PATH")

# ----------------------------
# 🔧 Azure Configuration
# ----------------------------
SUBSCRIPTION_ID = os.getenv("SUBSCRIPTION_ID")
RESOURCE_GROUP = os.getenv("RESOURCE_GROUP")
WORKSPACE_NAME = os.getenv("WORKSPACE_NAME")
SUB_ACC_PREFIX = os.getenv("SUB_ACC_PREFIX")
TOKEN_URL = "https://management.azure.com/.default"
API_VERSION = "2022-12-01-preview"

# ----------------------------
# 🔐 Azure Auth
# ----------------------------
print("🔑 Getting Azure access token...")
try:
    credential = DefaultAzureCredential(exclude_interactive_browser_credential=False)
    token = credential.get_token(TOKEN_URL).token
    print("✅ Successfully obtained Azure access token.")
except (CredentialUnavailableError, ClientAuthenticationError) as e:
    print(f"❌ Failed to obtain Azure access token: {e}")
    sys.exit(1)

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

# ----------------------------
# 🟥 Delete Connector Function
# ----------------------------
def delete_connector(sub_name):
    connector_id = f"{SUB_ACC_PREFIX}{sub_name}"
    url = (
        f"https://management.azure.com/subscriptions/{SUBSCRIPTION_ID}/"
        f"resourceGroups/{RESOURCE_GROUP}/providers/Microsoft.OperationalInsights/"
        f"workspaces/{WORKSPACE_NAME}/providers/Microsoft.SecurityInsights/"
        f"dataConnectors/{connector_id}?api-version={API_VERSION}"
    )

    print(f"🟥 Deleting connector for subaccount '{sub_name}' ...")
    try:
        response = requests.delete(url, headers=headers)
        if response.status_code in [200, 202, 204]:
            print(f"✅ Successfully deleted connector for subaccount '{sub_name}'")
        elif response.status_code == 404:
            print(f"⚠️ Connector for '{sub_name}' not found (already deleted?)")
        else:
            print(f"❌ Failed to delete {sub_name}: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"💥 Error deleting connector for subaccount '{sub_name}': {e}")

# ----------------------------
# 🧩 Main
# ----------------------------
if __name__ == "__main__":
    try:
        with open(FILE_PATH) as f:
            inputdata = json.load(f)
    except FileNotFoundError:
        print("❌ Input file not found.")
        sys.exit(1)

    subaccounts = inputdata.get("subaccounts", [])

    if not subaccounts or not isinstance(subaccounts, list):
        print("❌ Error: Input data must contain a 'subaccounts' array.")
        sys.exit(1)

    print(f"🔍 Found {len(subaccounts)} subaccounts. Starting bulk delete...\n")

    for idx, sub_data in enumerate(subaccounts, start=1):
        sub_name = sub_data.get("subaccount_name")
        if not sub_name:
            print(f"⚠️ Skipping subaccount #{idx}: Missing subaccount_name")
            continue
        delete_connector(sub_name)

    print("\n✅ Bulk delete process completed.")