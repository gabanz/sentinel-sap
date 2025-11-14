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
# Define sub-accounts
# ----------------------------
locals {
  subaccounts = {
    for i in range(var.subaccount_count) : "sub-acc-${i + 1}" => {
      auditlog_service_instance_name     = "auditlog-instance"
      auditlog_service_binding_name      = "auditlog-sentinel-key"
    }
  }
}

# ----------------------------
# Variables
# ----------------------------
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

variable "subaccount_count" {
  type    = number
  default = 3
}

# ----------------------------
# Resource: Create bulk sub-accounts
# ----------------------------
resource "btp_subaccount" "details" {
  for_each     = local.subaccounts
  name         = "btp-${each.key}"
  region       = "ap21"
  subdomain    = "${each.key}-${var.globalaccount_subdomain}"
}

# ----------------------------
# Data Source: Look up bulk Audit Log service plan
# ----------------------------
data "btp_subaccount_service_plan" "auditlog_plan" {
  for_each      = btp_subaccount.details
  subaccount_id = each.value.id
  offering_name = "auditlog-management"
  name          = "default"
}

# ----------------------------
# Resource: Create bulk Audit Log service instance
# ----------------------------
resource "btp_subaccount_service_instance" "auditlog_instance" {
  for_each            = btp_subaccount.details
  subaccount_id       = each.value.id
  serviceplan_id      = data.btp_subaccount_service_plan.auditlog_plan[each.key].id
  name                = local.subaccounts[each.key].auditlog_service_instance_name
}

# ----------------------------
# Resource: Create bulk Audit Log service binding
# ----------------------------
resource "btp_subaccount_service_binding" "auditlog_binding" {
  for_each               = btp_subaccount.details
  subaccount_id          = each.value.id
  service_instance_id    = btp_subaccount_service_instance.auditlog_instance[each.key].id
  name                   = local.subaccounts[each.key].auditlog_service_binding_name
}

# ----------------------------
# Outputs
# ----------------------------
output "auditlog_details" {
  value = {
    subaccounts = [
      for k, v in btp_subaccount.details : {
        subaccount_id                  = v.id
        subaccount_name                = v.name
        subaccount_subdomain           = v.subdomain
        auditlog_service_instance_id   = btp_subaccount_service_instance.auditlog_instance[k].id
        auditlog_service_instance_name = btp_subaccount_service_instance.auditlog_instance[k].name
        auditlog_service_binding_id    = btp_subaccount_service_binding.auditlog_binding[k].id
        auditlog_service_binding_name  = btp_subaccount_service_binding.auditlog_binding[k].name
        auditlog_service_credentials   = jsondecode(btp_subaccount_service_binding.auditlog_binding[k].credentials)
      }
    ]
  }
  sensitive = true
}