terraform {
  required_providers {
    btp = {
      source  = "SAP/btp"
      version = "~> 1.17.0"
    }
  }
}

provider "btp" {
  globalaccount = var.globalaccount_subdomain
  username = var.btp_username
  password = var.btp_password
}

# ----------------------------
# Variables
# ----------------------------
variable "subaccounts" {
  type = list(object({
    subaccount_id   = string
    subaccount_name = string
  }))
}

variable "globalaccount_subdomain" {
  description = "Global account subdomain"
  type        = string
}

variable "btp_username" {
  description = "BTP username"
  type        = string
}

variable "btp_password" {
  description = "BTP password"
  type        = string
  sensitive   = true
}

# ----------------------------
# Data Source: Sub-Account
# ----------------------------
data "btp_subaccount" "details" {
  for_each = { for idx, sub in var.subaccounts : idx => sub }
  id       = each.value.subaccount_id
}

# ----------------------------
# Data Source: Audit Log Service Plan
# ----------------------------
data "btp_subaccount_service_plan" "auditlog_plan" {
  for_each      = { for idx, sub in var.subaccounts : idx => sub }
  subaccount_id = each.value.subaccount_id
  offering_name = "auditlog-management"
  name          = "default"
}

# ----------------------------
# Resource: Audit Log Service Instance (Create if missing)
# ----------------------------
resource "btp_subaccount_service_instance" "auditlog_instance" {
  for_each      = { for idx, sub in var.subaccounts : idx => sub }
  subaccount_id = each.value.subaccount_id
  name          = "auditlog-instance"
  serviceplan_id = data.btp_subaccount_service_plan.auditlog_plan[each.key].id
}

# ----------------------------
# Resource: Audit Log Service Binding (Create if missing)
# ----------------------------
resource "btp_subaccount_service_binding" "auditlog_binding" {
  for_each            = { for idx, sub in var.subaccounts : idx => sub }
  subaccount_id       = each.value.subaccount_id
  service_instance_id = btp_subaccount_service_instance.auditlog_instance[each.key].id
  name                = "auditlog-sentinel-binding"
}

# ----------------------------
# Outputs
# ----------------------------
output "auditlog_details" {
  value = {
    subaccounts = [
        for idx, sub in var.subaccounts : {
        subaccount_id                          = var.subaccounts[idx].subaccount_id
        subaccount_name                        = var.subaccounts[idx].subaccount_name
        subaccount_subdomain                   = data.btp_subaccount.details[idx].subdomain
        auditlog_service_instance_id           = btp_subaccount_service_instance.auditlog_instance[idx].id
        auditlog_service_instance_name         = btp_subaccount_service_instance.auditlog_instance[idx].name
        auditlog_service_binding_id            = btp_subaccount_service_binding.auditlog_binding[idx].id
        auditlog_service_binding_name          = btp_subaccount_service_binding.auditlog_binding[idx].name
        auditlog_service_credentials           = jsondecode(btp_subaccount_service_binding.auditlog_binding[idx].credentials)
        }
    ]
  }
  sensitive = true
}