# BTP_Output_Creds

This Terraform template will output the credentials of Audit Log Management Service for specific SAP BTP Sub-accounts.

It also ensures that the **Audit Log Management service** is enabled for specified SAP BTP subaccounts. It will:

- Look up the Audit Log service plan in each subaccount.
- Create an Audit Log service instance if missing.
- Create an Audit Log service binding (key) if missing.
- Output the details for each subaccount, including:
  - Subaccount ID, name, and subdomain
  - Audit Log service instance ID and name
  - Audit Log service binding ID and name
  - Audit Log service binding credentials (decoded JSON)

---

## ✅ Prerequisites

- [Terraform](https://developer.hashicorp.com/terraform/download) installed.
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
  "subaccounts": [
    {
      "subaccount_id": "12345",
      "subaccount_name": "trial"
    },
    {
      "subaccount_id": "67890",
      "subaccount_name": "prod"
    }
  ]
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
      "subaccount_id": "12345",
      "subaccount_name": "trial",
      "subaccount_subdomain": "a5bbc824trial",
      "auditlog_service_instance_id": "abcd",
      "auditlog_service_instance_name": "auditlog-instance",
      "auditlog_service_binding_id": "efgh",
      "auditlog_service_binding_name": "auditlog-sentinel-binding",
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
- Ensure you have proper permissions to create service instances and bindings in each subaccount.
