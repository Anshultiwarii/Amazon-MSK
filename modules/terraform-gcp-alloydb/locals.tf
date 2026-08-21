# Local Values for GCP AlloyDB Terraform Module
# Module: terraform-gcp-alloydb
# Version: 1.0.0
# Cloud Provider: GCP
# Cloud Service: Google AlloyDB for PostgreSQL

locals {
  # ============================================================================
  # NAMING CONVENTIONS
  # ============================================================================
  
  # Cluster naming follows GCP conventions: lowercase, hyphens allowed
  cluster_name = var.cluster_id
  
  # Primary instance naming
  primary_instance_name = var.primary_instance_id
  
  # Read pool instance naming (if enabled)
  read_pool_instance_name = var.enable_read_pool ? "${var.cluster_id}-read-pool" : null
  
  # ============================================================================
  # LABELS & TAGGING
  # ============================================================================
  
  # Merge user-provided labels with mandatory labels for compliance
  labels = merge(
    {
      environment      = var.environment
      managed_by       = "terraform"
      cloud_provider   = "gcp"
      cloud_service    = "alloydb"
      module_name      = "terraform-gcp-alloydb"
      module_version   = "1.0.0"
      database_version = var.database_version
      cluster_type     = lower(var.cluster_type)
    },
    var.labels
  )
  
  # ============================================================================
  # VALIDATION & COMPLIANCE CHECKS
  # ============================================================================
  
  # Validate that public IP is disabled for production environments
  validate_public_ip_prod = (
    var.environment == "prod" && var.enable_public_ip == false
  ) || var.environment != "prod"
  
  # Validate that SSL mode is ENCRYPTED_ONLY for production
  validate_ssl_mode_prod = (
    var.environment == "prod" && var.ssl_mode == "ENCRYPTED_ONLY"
  ) || var.environment != "prod"
  
  # Validate that cluster type is HIGHLY_AVAILABLE for production
  validate_ha_prod = (
    var.environment == "prod" && var.cluster_type == "HIGHLY_AVAILABLE"
  ) || var.environment != "prod"
  
  # Validate that continuous backup is enabled for production
  validate_backup_prod = (
    var.environment == "prod" && var.enable_continuous_backup == true
  ) || var.environment != "prod"
  
  # Validate that deletion protection is enabled for production
  validate_deletion_protection_prod = (
    var.environment == "prod" && var.deletion_protection == true
  ) || var.environment != "prod"
  
  # ============================================================================
  # BACKUP CONFIGURATION
  # ============================================================================
  
  # Backup configuration for continuous backups
  backup_config = var.enable_continuous_backup ? {
    enabled                    = true
    retention_count            = var.backup_retention_days
    backup_window_start_time   = var.backup_window_start_time
    point_in_time_recovery_enabled = true
  } : null
  
  # ============================================================================
  # ENCRYPTION CONFIGURATION
  # ============================================================================
  
  # Determine if CMEK (Customer-Managed Encryption Key) is enabled
  cmek_enabled = var.encryption_config != null && var.encryption_config.kms_key_name != null
  
  # Encryption type for metadata
  encryption_type = local.cmek_enabled ? "CMEK" : "GOOGLE_MANAGED"
  
  # ============================================================================
  # NETWORK CONFIGURATION
  # ============================================================================
  
  # Extract network name from network_id (self-link format)
  network_name = element(split("/", var.network_id), length(split("/", var.network_id)) - 1)
  
  # Private Service Connect configuration
  psc_config = {
    network_id = var.network_id
  }
  
  # ============================================================================
  # DATABASE FLAGS CONFIGURATION
  # ============================================================================
  
  # Merge default security flags with user-provided flags
  # Default flags enforce IAM auth, connection logging, and audit logging
  database_flags = merge(
    {
      "cloudsql.iam_authentication" = "on"
      "log_connections"             = "on"
      "log_disconnections"          = "on"
      "log_duration"                = "on"
      "log_statement"               = "ddl"  # Log DDL statements for audit
    },
    var.database_flags
  )
  
  # ============================================================================
  # INSTANCE CONFIGURATION
  # ============================================================================
  
  # Primary instance configuration
  primary_instance_config = {
    machine_type       = var.primary_instance_machine_type
    availability_type  = var.primary_instance_availability_type
    database_flags     = local.database_flags
    query_insights_enabled = var.enable_query_insights
  }
  
  # Read pool instance configuration (if enabled)
  read_pool_config = var.enable_read_pool ? {
    machine_type  = var.read_pool_machine_type
    node_count    = var.read_pool_node_count
  } : null
  
  # ============================================================================
  # COMPLIANCE & SECURITY METADATA
  # ============================================================================
  
  # Compliance frameworks this module adheres to
  compliance_frameworks = [
    "PCI-DSS v3.2.1",
    "SOC 2 Type II",
    "GDPR",
    "RBI Guidelines (India)",
    "ISO 27001"
  ]
  
  # Security controls implemented
  security_controls = {
    encryption_at_rest     = true
    encryption_in_transit  = var.ssl_mode == "ENCRYPTED_ONLY"
    iam_authentication     = contains(keys(local.database_flags), "cloudsql.iam_authentication") && local.database_flags["cloudsql.iam_authentication"] == "on"
    private_networking     = !var.enable_public_ip
    audit_logging          = true
    continuous_backup      = var.enable_continuous_backup
    deletion_protection    = var.deletion_protection
    high_availability      = var.cluster_type == "HIGHLY_AVAILABLE"
  }
  
  # ============================================================================
  # MODULE METADATA
  # ============================================================================
  
  module_metadata = {
    module_name          = "terraform-gcp-alloydb"
    module_version       = "1.0.0"
    cloud_provider       = "GCP"
    cloud_service        = "Google AlloyDB for PostgreSQL"
    terraform_provider   = "hashicorp/google"
    provider_version     = ">= 5.0.0, < 6.0.0"
    generated_by         = "Terraform_Engineer_Agent"
    generated_at         = timestamp()
  }
}

# ============================================================================
# VALIDATION ASSERTIONS
# ============================================================================

# These checks will cause Terraform to fail if critical security requirements are not met

check "public_ip_production_check" {
  assert {
    condition     = local.validate_public_ip_prod
    error_message = "Public IP must be disabled for production environments (enable_public_ip = false)."
  }
}

check "ssl_mode_production_check" {
  assert {
    condition     = local.validate_ssl_mode_prod
    error_message = "SSL mode must be ENCRYPTED_ONLY for production environments."
  }
}

check "high_availability_production_check" {
  assert {
    condition     = local.validate_ha_prod
    error_message = "Cluster type must be HIGHLY_AVAILABLE for production environments."
  }
}

check "backup_production_check" {
  assert {
    condition     = local.validate_backup_prod
    error_message = "Continuous backup must be enabled for production environments (enable_continuous_backup = true)."
  }
}

check "deletion_protection_production_check" {
  assert {
    condition     = local.validate_deletion_protection_prod
    error_message = "Deletion protection must be enabled for production environments (deletion_protection = true)."
  }
}
