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

```shell
terraform init
```

Review the plan:

```shell
terraform plan -out plan.out
```

Apply the configuration:

```shell
terraform apply plan.out
```

Delete the resources if no longer needed:

```shell
terraform destroy
```

---

## ✅ Output Format

To view the output in JSON:

```shell
terraform output -json auditlog_details | jq .
```

The output schema is structured like this:

```json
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

---

## ✅ Notes

- Credentials are marked as sensitive in Terraform.
- Ensure you have proper permissions to create subaccounts, service instances, and bindings.
- Subaccount names and subdomains are generated dynamically based on subaccount_count.
