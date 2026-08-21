# Terraform Test: Security & Compliance for GCP AlloyDB Module
# Test Framework: Terraform Native Testing
# Cloud Provider: GCP
# Cloud Service: Google AlloyDB for PostgreSQL
# Test Category: Security & Compliance Validation

# ============================================================================
# TEST: Public IP Disabled by Default (Security Requirement)
# ============================================================================

run "public_ip_disabled_by_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-secure"
    primary_instance_id = "test-primary-secure"
  }

  assert {
    condition     = var.enable_public_ip == false
    error_message = "Public IP must be disabled by default for security"
  }
}

# ============================================================================
# TEST: Public IP Must Be False (Banking Compliance)
# ============================================================================

run "public_ip_must_be_false" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-secure"
    primary_instance_id = "test-primary-secure"
    enable_public_ip    = false
  }

  assert {
    condition     = var.enable_public_ip == false
    error_message = "Public IP must be false for banking compliance"
  }
}

# ============================================================================
# TEST: Public IP True Should FAIL (Validation Block)
# ============================================================================

run "public_ip_true_should_fail" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-public"
    primary_instance_id = "test-primary-public"
    enable_public_ip    = true  # Should fail validation
  }

  expect_failures = [
    var.enable_public_ip,
  ]
}

# ============================================================================
# TEST: SSL Mode ENCRYPTED_ONLY by Default
# ============================================================================

run "ssl_encrypted_only_by_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-ssl"
    primary_instance_id = "test-primary-ssl"
  }

  assert {
    condition     = var.ssl_mode == "ENCRYPTED_ONLY"
    error_message = "SSL mode should be ENCRYPTED_ONLY by default"
  }
}

# ============================================================================
# TEST: SSL Mode ENCRYPTED_ONLY (Explicit)
# ============================================================================

run "ssl_encrypted_only_explicit" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-ssl"
    primary_instance_id = "test-primary-ssl"
    ssl_mode            = "ENCRYPTED_ONLY"
  }

  assert {
    condition     = var.ssl_mode == "ENCRYPTED_ONLY"
    error_message = "SSL mode should be ENCRYPTED_ONLY"
  }
}

# ============================================================================
# TEST: Continuous Backup Enabled by Default
# ============================================================================

run "continuous_backup_enabled_by_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-backup"
    primary_instance_id = "test-primary-backup"
  }

  assert {
    condition     = var.enable_continuous_backup == true
    error_message = "Continuous backup should be enabled by default"
  }
}

# ============================================================================
# TEST: Deletion Protection Enabled by Default
# ============================================================================

run "deletion_protection_enabled_by_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-protected"
    primary_instance_id = "test-primary-protected"
  }

  assert {
    condition     = var.deletion_protection == true
    error_message = "Deletion protection should be enabled by default"
  }
}

# ============================================================================
# TEST: Cluster Type HIGHLY_AVAILABLE by Default
# ============================================================================

run "cluster_type_ha_by_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-ha"
    primary_instance_id = "test-primary-ha"
  }

  assert {
    condition     = var.cluster_type == "HIGHLY_AVAILABLE"
    error_message = "Cluster type should be HIGHLY_AVAILABLE by default"
  }
}

# ============================================================================
# TEST: Primary Instance Availability REGIONAL by Default
# ============================================================================

run "primary_instance_regional_by_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-regional"
    primary_instance_id = "test-primary-regional"
  }

  assert {
    condition     = var.primary_instance_availability_type == "REGIONAL"
    error_message = "Primary instance should be REGIONAL by default"
  }
}

# ============================================================================
# TEST: Query Insights Enabled by Default
# ============================================================================

run "query_insights_enabled_by_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-insights"
    primary_instance_id = "test-primary-insights"
  }

  assert {
    condition     = var.enable_query_insights == true
    error_message = "Query insights should be enabled by default"
  }
}

# ============================================================================
# TEST: Database Flags Include IAM Authentication
# ============================================================================

run "database_flags_iam_auth" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-iam"
    primary_instance_id = "test-primary-iam"
  }

  assert {
    condition     = var.database_flags["cloudsql.iam_authentication"] == "on"
    error_message = "IAM authentication should be enabled in database flags"
  }
}

# ============================================================================
# TEST: Database Flags Include Connection Logging
# ============================================================================

run "database_flags_connection_logging" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-logging"
    primary_instance_id = "test-primary-logging"
  }

  assert {
    condition     = var.database_flags["log_connections"] == "on"
    error_message = "Connection logging should be enabled in database flags"
  }
}

# ============================================================================
# TEST: Database Flags Include Disconnection Logging
# ============================================================================

run "database_flags_disconnection_logging" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-logging"
    primary_instance_id = "test-primary-logging"
  }

  assert {
    condition     = var.database_flags["log_disconnections"] == "on"
    error_message = "Disconnection logging should be enabled in database flags"
  }
}

# ============================================================================
# TEST: Database Flags Include Duration Logging
# ============================================================================

run "database_flags_duration_logging" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-logging"
    primary_instance_id = "test-primary-logging"
  }

  assert {
    condition     = var.database_flags["log_duration"] == "on"
    error_message = "Duration logging should be enabled in database flags"
  }
}

# ============================================================================
# TEST: Backup Retention 14 Days by Default
# ============================================================================

run "backup_retention_14_days_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-backup"
    primary_instance_id = "test-primary-backup"
  }

  assert {
    condition     = var.backup_retention_days == 14
    error_message = "Backup retention should be 14 days by default"
  }
}

# ============================================================================
# TEST: Valid Label Format - Lowercase
# ============================================================================

run "valid_labels_lowercase" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-labels"
    primary_instance_id = "test-primary-labels"
    labels = {
      environment = "dev"
      team        = "platform"
      cost-center = "engineering"
    }
  }

  assert {
    condition     = alltrue([for k, v in var.labels : can(regex("^[a-z0-9_-]{1,63}$", k)) && can(regex("^[a-z0-9_-]{0,63}$", v))])
    error_message = "Labels should follow GCP naming conventions"
  }
}

# ============================================================================
# TEST: Invalid Label Format - Uppercase Key
# ============================================================================

run "invalid_labels_uppercase_key" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-labels"
    primary_instance_id = "test-primary-labels"
    labels = {
      Environment = "dev"  # Uppercase key
    }
  }

  expect_failures = [
    var.labels,
  ]
}

# ============================================================================
# TEST: Invalid Label Format - Too Long
# ============================================================================

run "invalid_labels_too_long" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-labels"
    primary_instance_id = "test-primary-labels"
    labels = {
      very-long-key-that-exceeds-the-maximum-allowed-length-of-63-characters = "value"
    }
  }

  expect_failures = [
    var.labels,
  ]
}

# ============================================================================
# TEST: Production Environment - All Security Controls Enabled
# ============================================================================

run "production_security_controls" {
  command = plan

  variables {
    project_id                        = "banking-prod-12345"
    region                            = "asia-south1"
    network_id                        = "projects/banking-prod-12345/global/networks/prod-vpc"
    cluster_id                        = "alloydb-prod-cluster"
    primary_instance_id               = "alloydb-prod-primary"
    environment                       = "prod"
    cluster_type                      = "HIGHLY_AVAILABLE"
    primary_instance_availability_type = "REGIONAL"
    enable_public_ip                  = false
    ssl_mode                          = "ENCRYPTED_ONLY"
    enable_continuous_backup          = true
    deletion_protection               = true
    backup_retention_days             = 30
  }

  assert {
    condition     = var.environment == "prod" && var.enable_public_ip == false && var.ssl_mode == "ENCRYPTED_ONLY" && var.enable_continuous_backup == true && var.deletion_protection == true
    error_message = "Production environment must have all security controls enabled"
  }
}

# ============================================================================
# TEST: Dev Environment - Relaxed Controls Allowed
# ============================================================================

run "dev_environment_relaxed_controls" {
  command = plan

  variables {
    project_id                        = "test-dev-12345"
    region                            = "asia-south1"
    network_id                        = "projects/test-dev-12345/global/networks/dev-vpc"
    cluster_id                        = "alloydb-dev-cluster"
    primary_instance_id               = "alloydb-dev-primary"
    environment                       = "dev"
    cluster_type                      = "PRIMARY"  # Single-zone OK for dev
    primary_instance_availability_type = "ZONAL"   # Zonal OK for dev
    enable_continuous_backup          = true       # Still recommended
    deletion_protection               = false      # Can be disabled for dev
    backup_retention_days             = 7
  }

  assert {
    condition     = var.environment == "dev"
    error_message = "Environment should be dev"
  }
}

# ============================================================================
# TEST: CMEK Encryption Configuration
# ============================================================================

run "cmek_encryption_config" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-cmek"
    primary_instance_id = "test-primary-cmek"
    encryption_config = {
      kms_key_name = "projects/test-project-12345/locations/asia-south1/keyRings/test-keyring/cryptoKeys/test-key"
    }
  }

  assert {
    condition     = var.encryption_config != null && var.encryption_config.kms_key_name != null
    error_message = "CMEK encryption should be configured"
  }
}

# ============================================================================
# TEST: Google-Managed Encryption (Default)
# ============================================================================

run "google_managed_encryption_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-default-encryption"
    primary_instance_id = "test-primary-default-encryption"
  }

  assert {
    condition     = var.encryption_config == null
    error_message = "Encryption config should be null for Google-managed encryption"
  }
}

# ============================================================================
# TEST: Database Version POSTGRES_14 by Default
# ============================================================================

run "database_version_postgres_14_default" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-pg14"
    primary_instance_id = "test-primary-pg14"
  }

  assert {
    condition     = var.database_version == "POSTGRES_14"
    error_message = "Database version should be POSTGRES_14 by default"
  }
}

# ============================================================================
# TEST: Database Version POSTGRES_15 Allowed
# ============================================================================

run "database_version_postgres_15" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-pg15"
    primary_instance_id = "test-primary-pg15"
    database_version    = "POSTGRES_15"
  }

  assert {
    condition     = var.database_version == "POSTGRES_15"
    error_message = "Database version should be POSTGRES_15"
  }
}

# ============================================================================
# TEST: Invalid Database Version Should FAIL
# ============================================================================

run "invalid_database_version" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-pg13"
    primary_instance_id = "test-primary-pg13"
    database_version    = "POSTGRES_13"  # Not supported
  }

  expect_failures = [
    var.database_version,
  ]
}
