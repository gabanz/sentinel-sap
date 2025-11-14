# BTP_Create_SubAccounts

This Terraform template creates SAP BTP subaccounts in bulk and setup Audit Log for each subaccounts.

It automates the creation of **multiple SAP BTP subaccounts** and ensures that the **Audit Log Management service** is enabled for each subaccount. It will:

- Create a specified number of subaccounts in the global account.
- Look up the Audit Log service plan for each subaccount.
- Create an Audit Log service instance in each subaccount.
- Create an Audit Log service binding (key) for each instance.
- Output the details for all subaccounts, including:
  - Subaccount ID, name, and subdomain
  - Audit Log service instance ID and name
  - Audit Log service binding ID and name
  - Audit Log service binding credentials (decoded JSON)

---

## ✅ Prerequisites

- Terraform installed.
- SAP BTP global account credentials with sufficient permissions.
- SAP BTP Terraform provider (`SAP/btp`).

---

## ✅ Variables

Add a `terraform.tfvars.json` which includes the following information:

| Variable                  | Description                          |
|---------------------------|--------------------------------------|
| `globalaccount_subdomain`| Global account subdomain            |
| `btp_username`           | SAP BTP username                   |
| `btp_password`           | SAP BTP password                   |
| `subaccount_count`       | Number of subaccounts to create    |

Example:

```json
{
  "globalaccount_subdomain": "my-global-account",
  "btp_username": "user@example.com",
  "btp_password": "secret",
  "subaccount_count": 50
}
```

---

## ✅ Usage

Initialize Terraform:

```Shell
terraform init
```

Review the plan:

```Shell
terraform plan -out plan.out
```

Apply the configuration:

```Shell
terraform apply plan.out
```

---

## ✅ Output Format

The output schema is structured like this:

```JSON
{
  "subaccounts": [
    {
      "subaccount_id": "abcd1234",
      "subaccount_name": "btp-sub-acc-1",
      "subaccount_subdomain": "sub-acc-1-my-global-account",
      "auditlog_service_instance_id": "inst-123",
      "auditlog_service_instance_name": "auditlog-instance",
      "auditlog_service_binding_id": "bind-456",
      "auditlog_service_binding_name": "auditlog-sentinel-key",
      "auditlog_service_credentials": {
        "uaa": {
          "apiurl": "https://uaa.example.com",
          "clientid": "client-id",
          "clientsecret": "client-secret"
        },
        "url": "https://auditlog.example.com"
      }
    }
  ]
}
```

To view the output in JSON:

```Shell
terraform output -json auditlog_details | jq .
```

---

## ✅ Notes

Credentials are marked as sensitive in Terraform.
Ensure you have proper permissions to create subaccounts, service instances, and bindings.
Subaccount names and subdomains are generated dynamically based on subaccount_count.
