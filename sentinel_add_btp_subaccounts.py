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
LOCATION = os.getenv("LOCATION")
DATA_COLLECTION_ENDPOINT = os.getenv("DATA_COLLECTION_ENDPOINT")
DATA_COLLECTION_RULE_IMMUTABLE_ID = os.getenv("DATA_COLLECTION_RULE_IMMUTABLE_ID")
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
    exit(1)

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

# ----------------------------
# 🚀 Create Connector Function
# ----------------------------
def create_connector(sub_name, creds):
    connector_id = f"{SUB_ACC_PREFIX}{sub_name}"
    url = (
        f"https://management.azure.com/subscriptions/{SUBSCRIPTION_ID}/"
        f"resourceGroups/{RESOURCE_GROUP}/providers/Microsoft.OperationalInsights/"
        f"workspaces/{WORKSPACE_NAME}/providers/Microsoft.SecurityInsights/"
        f"dataConnectors/{connector_id}?api-version={API_VERSION}"
    )

    uaa = creds["uaa"]
    audit_url = creds["url"]

    payload = {
        "kind": "RestApiPoller",
        "location": LOCATION,
        "properties": {
            "connectorDefinitionName": "SAPBTPAuditEvents",
            "dcrConfig": {
                "dataCollectionEndpoint": DATA_COLLECTION_ENDPOINT,
                "dataCollectionRuleImmutableId": DATA_COLLECTION_RULE_IMMUTABLE_ID,
                "streamName": "Custom-SAPBTPAuditLog_CL"
            },
            "dataType": "SAPBTPAuditLog_CL",
            "addOnAttributes": {
                "SubaccountName": sub_name
            },
            "auth": {
                "type": "OAuth2",
                "ClientSecret": uaa["clientsecret"],
                "ClientId": uaa["clientid"],
                "GrantType": "client_credentials",
                "TokenEndpoint": f"{uaa['url']}/oauth/token?grant_type=client_credentials",
                "TokenEndpointHeaders": {
                    "Content-Type": "application/x-www-form-urlencoded"
                }
            },
            "request": {
                "apiEndpoint": f"{audit_url.rstrip('/')}/auditlog/v2/auditlogrecords",
                "httpMethod": "Get",
                "queryWindowInMin": 5,
                "queryTimeFormat": "yyyy-MM-ddTHH:mm:ss.fff",
                "retryCount": 3,
                "timeoutInSeconds": 60,
                "startTimeAttributeName": "time_from",
                "endTimeAttributeName": "time_to",
                "headers": {
                    "Accept": "application/json",
                    "User-Agent": "Scuba"
                }
            },
            "response": {
                "eventsJsonPaths": ["$"]
            },
            "paging": {
                "pagingType": "NextPageToken",
                "nextPageTokenResponseHeader": "paging",
                "nextPageParaName": "handle"
            }
        }
    }

    print(f"🟦 Creating connector for subaccount '{sub_name}' ...")
    try:
        response = requests.put(url, headers=headers, json=payload)
        if response.status_code in [200, 201]:
            print(f"✅ Successfully created connector for subaccount '{sub_name}'")
        else:
            print(f"❌ Failed {sub_name}: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"💥 Error creating connector for subaccount '{sub_name}': {e}")

# ----------------------------
# 🧩 Main
# ----------------------------
if __name__ == "__main__":
    with open(FILE_PATH) as f:
        inputdata = json.load(f)

    subaccounts = inputdata.get("subaccounts", [])

    # Validate JSON structure
    if "subaccounts" not in inputdata or not isinstance(inputdata["subaccounts"], list):
        print("❌ Error: Input data must contain a 'subaccounts' array.")
        sys.exit(1)

    for idx, sub_data in enumerate(subaccounts, start=1):
        try:
            sub_name = sub_data.get("subaccount_name")
            sub_id = sub_data.get("subaccount_id")
            creds = sub_data.get("auditlog_service_credentials", {})
            uaa = creds.get("uaa", {})

            # Basic required field checks
            required_fields = [
                ("auditlog url", creds.get("url")),
                ("uaa url", uaa.get("url")),
                ("clientid", uaa.get("clientid")),
                ("clientsecret", uaa.get("clientsecret")),
            ]

            missing = [name for name, value in required_fields if not value]
            if missing:
                print(f"⚠️ Skipping subaccount #{idx} ({sub_name}): Missing {', '.join(missing)}")
                continue

            print(f"✅ Validated subaccount #{idx}. (Name: {sub_name}, ID: {sub_id})")

            create_connector(sub_name, creds)

        except Exception as e:
            print(f"❌ Error parsing subaccount '{idx}': {e}")
