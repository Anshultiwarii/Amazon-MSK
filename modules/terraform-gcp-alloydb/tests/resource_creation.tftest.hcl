# Terraform Test: Resource Creation Logic for GCP AlloyDB Module
# Test Framework: Terraform Native Testing
# Cloud Provider: GCP
# Cloud Service: Google AlloyDB for PostgreSQL
# Test Category: Resource Creation & Configuration Logic

# ============================================================================
# TEST: Minimal Configuration - Cluster and Primary Instance Created
# ============================================================================

run "minimal_config_cluster_created" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-minimal"
    primary_instance_id = "test-primary-minimal"
  }

  # Verify cluster resource is planned
  assert {
    condition     = google_alloydb_cluster.main.cluster_id == "test-cluster-minimal"
    error_message = "Cluster ID should match input variable"
  }

  # Verify primary instance resource is planned
  assert {
    condition     = google_alloydb_instance.primary.instance_id == "test-primary-minimal"
    error_message = "Primary instance ID should match input variable"
  }

  # Verify cluster type is HIGHLY_AVAILABLE by default
  assert {
    condition     = google_alloydb_cluster.main.cluster_type == "HIGHLY_AVAILABLE"
    error_message = "Cluster type should be HIGHLY_AVAILABLE by default"
  }

  # Verify database version is POSTGRES_14 by default
  assert {
    condition     = google_alloydb_cluster.main.database_version == "POSTGRES_14"
    error_message = "Database version should be POSTGRES_14 by default"
  }
}

# ============================================================================
# TEST: Read Pool NOT Created When Disabled (Default)
# ============================================================================

run "read_pool_not_created_when_disabled" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-no-read-pool"
    primary_instance_id = "test-primary-no-read-pool"
    enable_read_pool    = false
  }

  # Verify read pool is not created
  assert {
    condition     = length(google_alloydb_instance.read_pool) == 0
    error_message = "Read pool should not be created when enable_read_pool is false"
  }
}

# ============================================================================
# TEST: Read Pool Created When Enabled
# ============================================================================

run "read_pool_created_when_enabled" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-with-read-pool"
    primary_instance_id = "test-primary-with-read-pool"
    enable_read_pool    = true
    read_pool_node_count = 2
  }

  # Verify read pool is created
  assert {
    condition     = length(google_alloydb_instance.read_pool) == 1
    error_message = "Read pool should be created when enable_read_pool is true"
  }

  # Verify read pool instance type
  assert {
    condition     = google_alloydb_instance.read_pool[0].instance_type == "READ_POOL"
    error_message = "Read pool instance type should be READ_POOL"
  }

  # Verify read pool node count
  assert {
    condition     = google_alloydb_instance.read_pool[0].read_pool_config[0].node_count == 2
    error_message = "Read pool node count should match input variable"
  }
}

# ============================================================================
# TEST: Cluster Labels Include Mandatory Labels
# ============================================================================

run "cluster_labels_include_mandatory" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-labels"
    primary_instance_id = "test-primary-labels"
    environment         = "dev"
  }

  # Verify mandatory labels are present
  assert {
    condition     = local.labels["environment"] == "dev"
    error_message = "Labels should include environment"
  }

  assert {
    condition     = local.labels["managed_by"] == "terraform"
    error_message = "Labels should include managed_by = terraform"
  }

  assert {
    condition     = local.labels["cloud_provider"] == "gcp"
    error_message = "Labels should include cloud_provider = gcp"
  }

  assert {
    condition     = local.labels["cloud_service"] == "alloydb"
    error_message = "Labels should include cloud_service = alloydb"
  }
}

# ============================================================================
# TEST: User-Provided Labels Merged with Mandatory Labels
# ============================================================================

run "user_labels_merged_with_mandatory" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-custom-labels"
    primary_instance_id = "test-primary-custom-labels"
    labels = {
      team        = "platform"
      cost-center = "engineering"
    }
  }

  # Verify user labels are present
  assert {
    condition     = local.labels["team"] == "platform"
    error_message = "Labels should include user-provided team label"
  }

  assert {
    condition     = local.labels["cost-center"] == "engineering"
    error_message = "Labels should include user-provided cost-center label"
  }

  # Verify mandatory labels are still present
  assert {
    condition     = local.labels["managed_by"] == "terraform"
    error_message = "Mandatory labels should still be present"
  }
}

# ============================================================================
# TEST: Continuous Backup Configuration When Enabled
# ============================================================================

run "continuous_backup_config_when_enabled" {
  command = plan

  variables {
    project_id            = "test-project-12345"
    region                = "asia-south1"
    network_id            = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id            = "test-cluster-backup"
    primary_instance_id   = "test-primary-backup"
    enable_continuous_backup = true
    backup_retention_days = 21
  }

  # Verify continuous backup is configured
  assert {
    condition     = length(google_alloydb_cluster.main.continuous_backup_config) > 0
    error_message = "Continuous backup config should be present when enabled"
  }

  # Verify backup retention
  assert {
    condition     = google_alloydb_cluster.main.continuous_backup_config[0].recovery_window_days == 21
    error_message = "Backup retention should match input variable"
  }
}

# ============================================================================
# TEST: Continuous Backup NOT Configured When Disabled
# ============================================================================

run "continuous_backup_not_configured_when_disabled" {
  command = plan

  variables {
    project_id            = "test-project-12345"
    region                = "asia-south1"
    network_id            = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id            = "test-cluster-no-backup"
    primary_instance_id   = "test-primary-no-backup"
    enable_continuous_backup = false
  }

  # Verify continuous backup is not configured
  assert {
    condition     = length(google_alloydb_cluster.main.continuous_backup_config) == 0
    error_message = "Continuous backup config should not be present when disabled"
  }
}

# ============================================================================
# TEST: CMEK Encryption Configuration When Provided
# ============================================================================

run "cmek_encryption_when_provided" {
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

  # Verify CMEK encryption is configured
  assert {
    condition     = length(google_alloydb_cluster.main.encryption_config) > 0
    error_message = "Encryption config should be present when CMEK is provided"
  }

  # Verify KMS key name
  assert {
    condition     = google_alloydb_cluster.main.encryption_config[0].kms_key_name == "projects/test-project-12345/locations/asia-south1/keyRings/test-keyring/cryptoKeys/test-key"
    error_message = "KMS key name should match input variable"
  }
}

# ============================================================================
# TEST: Google-Managed Encryption When CMEK Not Provided
# ============================================================================

run "google_managed_encryption_when_cmek_not_provided" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-default-encryption"
    primary_instance_id = "test-primary-default-encryption"
  }

  # Verify CMEK encryption is not configured
  assert {
    condition     = length(google_alloydb_cluster.main.encryption_config) == 0
    error_message = "Encryption config should not be present when CMEK is not provided (Google-managed encryption)"
  }
}

# ============================================================================
# TEST: Initial User Password Generated When Not Provided
# ============================================================================

run "initial_user_password_generated" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-user"
    primary_instance_id = "test-primary-user"
    initial_user = {
      user = "admin"
    }
  }

  # Verify random password resource is created
  assert {
    condition     = length(random_password.initial_user_password) == 1
    error_message = "Random password should be generated when initial_user.password is not provided"
  }

  # Verify password length is 32
  assert {
    condition     = random_password.initial_user_password[0].length == 32
    error_message = "Generated password length should be 32 characters"
  }
}

# ============================================================================
# TEST: Initial User Password NOT Generated When Provided
# ============================================================================

run "initial_user_password_not_generated_when_provided" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-user-provided"
    primary_instance_id = "test-primary-user-provided"
    initial_user = {
      user     = "admin"
      password = "provided-password-12345"
    }
  }

  # Verify random password resource is not created
  assert {
    condition     = length(random_password.initial_user_password) == 0
    error_message = "Random password should not be generated when initial_user.password is provided"
  }
}

# ============================================================================
# TEST: Initial User NOT Configured When Not Provided
# ============================================================================

run "initial_user_not_configured_when_not_provided" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-no-user"
    primary_instance_id = "test-primary-no-user"
  }

  # Verify initial user is not configured
  assert {
    condition     = length(google_alloydb_cluster.main.initial_user) == 0
    error_message = "Initial user should not be configured when not provided"
  }

  # Verify random password is not generated
  assert {
    condition     = length(random_password.initial_user_password) == 0
    error_message = "Random password should not be generated when initial_user is not provided"
  }
}

# ============================================================================
# TEST: Database Flags Merged with Defaults
# ============================================================================

run "database_flags_merged_with_defaults" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-flags"
    primary_instance_id = "test-primary-flags"
    database_flags = {
      "max_connections" = "200"
    }
  }

  # Verify default flags are present
  assert {
    condition     = local.database_flags["cloudsql.iam_authentication"] == "on"
    error_message = "Default database flags should include IAM authentication"
  }

  assert {
    condition     = local.database_flags["log_connections"] == "on"
    error_message = "Default database flags should include connection logging"
  }

  # Verify user-provided flags are present
  assert {
    condition     = local.database_flags["max_connections"] == "200"
    error_message = "User-provided database flags should be merged"
  }
}

# ============================================================================
# TEST: Query Insights Configured When Enabled
# ============================================================================

run "query_insights_configured_when_enabled" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-insights"
    primary_instance_id = "test-primary-insights"
    enable_query_insights = true
  }

  # Verify query insights is configured
  assert {
    condition     = length(google_alloydb_instance.primary.query_insights_config) > 0
    error_message = "Query insights config should be present when enabled"
  }

  # Verify query insights settings
  assert {
    condition     = google_alloydb_instance.primary.query_insights_config[0].query_string_length == 1024
    error_message = "Query string length should be 1024"
  }

  assert {
    condition     = google_alloydb_instance.primary.query_insights_config[0].record_application_tags == true
    error_message = "Record application tags should be enabled"
  }
}

# ============================================================================
# TEST: Query Insights NOT Configured When Disabled
# ============================================================================

run "query_insights_not_configured_when_disabled" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-no-insights"
    primary_instance_id = "test-primary-no-insights"
    enable_query_insights = false
  }

  # Verify query insights is not configured
  assert {
    condition     = length(google_alloydb_instance.primary.query_insights_config) == 0
    error_message = "Query insights config should not be present when disabled"
  }
}

# ============================================================================
# TEST: Monitoring Alert Policies Created for Production
# ============================================================================

run "monitoring_alerts_created_for_production" {
  command = plan

  variables {
    project_id          = "banking-prod-12345"
    region              = "asia-south1"
    network_id          = "projects/banking-prod-12345/global/networks/prod-vpc"
    cluster_id          = "alloydb-prod-cluster"
    primary_instance_id = "alloydb-prod-primary"
    environment         = "prod"
  }

  # Verify CPU alert policy is created
  assert {
    condition     = length(google_monitoring_alert_policy.alloydb_cpu_utilization) == 1
    error_message = "CPU utilization alert policy should be created for production"
  }

  # Verify memory alert policy is created
  assert {
    condition     = length(google_monitoring_alert_policy.alloydb_memory_utilization) == 1
    error_message = "Memory utilization alert policy should be created for production"
  }

  # Verify disk alert policy is created
  assert {
    condition     = length(google_monitoring_alert_policy.alloydb_disk_utilization) == 1
    error_message = "Disk utilization alert policy should be created for production"
  }
}

# ============================================================================
# TEST: Monitoring Alert Policies NOT Created for Dev
# ============================================================================

run "monitoring_alerts_not_created_for_dev" {
  command = plan

  variables {
    project_id          = "test-dev-12345"
    region              = "asia-south1"
    network_id          = "projects/test-dev-12345/global/networks/dev-vpc"
    cluster_id          = "alloydb-dev-cluster"
    primary_instance_id = "alloydb-dev-primary"
    environment         = "dev"
  }

  # Verify alert policies are not created for dev
  assert {
    condition     = length(google_monitoring_alert_policy.alloydb_cpu_utilization) == 0
    error_message = "CPU alert policy should not be created for dev environment"
  }

  assert {
    condition     = length(google_monitoring_alert_policy.alloydb_memory_utilization) == 0
    error_message = "Memory alert policy should not be created for dev environment"
  }

  assert {
    condition     = length(google_monitoring_alert_policy.alloydb_disk_utilization) == 0
    error_message = "Disk alert policy should not be created for dev environment"
  }
}

# ============================================================================
# TEST: Locals - Network Name Extraction
# ============================================================================

run "locals_network_name_extraction" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/vpc-dev"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
  }

  # Verify network name is correctly extracted
  assert {
    condition     = local.network_name == "vpc-dev"
    error_message = "Network name should be extracted from network_id self-link"
  }
}

# ============================================================================
# TEST: Locals - Read Pool Instance Name
# ============================================================================

run "locals_read_pool_instance_name" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
    enable_read_pool    = true
  }

  # Verify read pool instance name is correctly generated
  assert {
    condition     = local.read_pool_instance_name == "test-cluster-read-pool"
    error_message = "Read pool instance name should be cluster_id + '-read-pool'"
  }
}

# ============================================================================
# TEST: Locals - CMEK Enabled Detection
# ============================================================================

run "locals_cmek_enabled_detection" {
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

  # Verify CMEK is detected as enabled
  assert {
    condition     = local.cmek_enabled == true
    error_message = "CMEK should be detected as enabled when kms_key_name is provided"
  }

  # Verify encryption type is CMEK
  assert {
    condition     = local.encryption_type == "CMEK"
    error_message = "Encryption type should be CMEK when kms_key_name is provided"
  }
}

# ============================================================================
# TEST: Locals - Google-Managed Encryption Detection
# ============================================================================

run "locals_google_managed_encryption_detection" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-default"
    primary_instance_id = "test-primary-default"
  }

  # Verify CMEK is detected as disabled
  assert {
    condition     = local.cmek_enabled == false
    error_message = "CMEK should be detected as disabled when kms_key_name is not provided"
  }

  # Verify encryption type is Google-managed
  assert {
    condition     = local.encryption_type == "GOOGLE_MANAGED"
    error_message = "Encryption type should be GOOGLE_MANAGED when kms_key_name is not provided"
  }
}
