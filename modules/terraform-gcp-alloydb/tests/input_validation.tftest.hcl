# Terraform Test: Input Validation for GCP AlloyDB Module
# Test Framework: Terraform Native Testing
# Cloud Provider: GCP
# Cloud Service: Google AlloyDB for PostgreSQL
# Test Category: Input Validation

# ============================================================================
# TEST: Valid Environment - DEV
# ============================================================================

run "valid_environment_dev" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-dev"
    primary_instance_id = "test-primary-dev"
    environment         = "dev"
  }

  assert {
    condition     = var.environment == "dev"
    error_message = "Environment should be 'dev'"
  }
}

# ============================================================================
# TEST: Valid Environment - STAGING
# ============================================================================

run "valid_environment_staging" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-staging"
    primary_instance_id = "test-primary-staging"
    environment         = "staging"
  }

  assert {
    condition     = var.environment == "staging"
    error_message = "Environment should be 'staging'"
  }
}

# ============================================================================
# TEST: Valid Environment - PROD
# ============================================================================

run "valid_environment_prod" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-prod"
    primary_instance_id = "test-primary-prod"
    environment         = "prod"
  }

  assert {
    condition     = var.environment == "prod"
    error_message = "Environment should be 'prod'"
  }
}

# ============================================================================
# TEST: Invalid Environment - Should FAIL
# ============================================================================

run "invalid_environment" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-invalid"
    primary_instance_id = "test-primary-invalid"
    environment         = "production"  # Invalid value
  }

  expect_failures = [
    var.environment,
  ]
}

# ============================================================================
# TEST: Valid GCP Region - asia-south1
# ============================================================================

run "valid_region_asia_south1" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-asia"
    primary_instance_id = "test-primary-asia"
  }

  assert {
    condition     = var.region == "asia-south1"
    error_message = "Region should be 'asia-south1'"
  }
}

# ============================================================================
# TEST: Valid GCP Region - us-central1
# ============================================================================

run "valid_region_us_central1" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "us-central1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-us"
    primary_instance_id = "test-primary-us"
  }

  assert {
    condition     = var.region == "us-central1"
    error_message = "Region should be 'us-central1'"
  }
}

# ============================================================================
# TEST: Valid GCP Region - europe-west1
# ============================================================================

run "valid_region_europe_west1" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "europe-west1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-eu"
    primary_instance_id = "test-primary-eu"
  }

  assert {
    condition     = var.region == "europe-west1"
    error_message = "Region should be 'europe-west1'"
  }
}

# ============================================================================
# TEST: Invalid GCP Region - Should FAIL
# ============================================================================

run "invalid_region" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "us-west1"  # Not in approved list
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster-invalid"
    primary_instance_id = "test-primary-invalid"
  }

  expect_failures = [
    var.region,
  ]
}

# ============================================================================
# TEST: Valid Project ID Format
# ============================================================================

run "valid_project_id" {
  command = plan

  variables {
    project_id          = "banking-prod-12345"
    region              = "asia-south1"
    network_id          = "projects/banking-prod-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
  }

  assert {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "Project ID should match GCP format"
  }
}

# ============================================================================
# TEST: Invalid Project ID - Too Short
# ============================================================================

run "invalid_project_id_too_short" {
  command = plan

  variables {
    project_id          = "test"  # Too short (< 6 characters)
    region              = "asia-south1"
    network_id          = "projects/test/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
  }

  expect_failures = [
    var.project_id,
  ]
}

# ============================================================================
# TEST: Invalid Project ID - Uppercase
# ============================================================================

run "invalid_project_id_uppercase" {
  command = plan

  variables {
    project_id          = "Test-Project-12345"  # Contains uppercase
    region              = "asia-south1"
    network_id          = "projects/Test-Project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
  }

  expect_failures = [
    var.project_id,
  ]
}

# ============================================================================
# TEST: Valid Cluster ID Format
# ============================================================================

run "valid_cluster_id" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "alloydb-dev-cluster"
    primary_instance_id = "alloydb-dev-primary"
  }

  assert {
    condition     = can(regex("^[a-z][a-z0-9-]{2,62}$", var.cluster_id))
    error_message = "Cluster ID should match AlloyDB naming format"
  }
}

# ============================================================================
# TEST: Invalid Cluster ID - Too Short
# ============================================================================

run "invalid_cluster_id_too_short" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "ab"  # Too short (< 4 characters)
    primary_instance_id = "test-primary"
  }

  expect_failures = [
    var.cluster_id,
  ]
}

# ============================================================================
# TEST: Invalid Cluster ID - Starts with Number
# ============================================================================

run "invalid_cluster_id_starts_with_number" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "1-test-cluster"  # Starts with number
    primary_instance_id = "test-primary"
  }

  expect_failures = [
    var.cluster_id,
  ]
}

# ============================================================================
# TEST: Invalid Cluster ID - Contains Uppercase
# ============================================================================

run "invalid_cluster_id_uppercase" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "Test-Cluster"  # Contains uppercase
    primary_instance_id = "test-primary"
  }

  expect_failures = [
    var.cluster_id,
  ]
}

# ============================================================================
# TEST: Valid Network ID Format
# ============================================================================

run "valid_network_id" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/vpc-dev"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
  }

  assert {
    condition     = can(regex("^projects/[^/]+/global/networks/[^/]+$", var.network_id))
    error_message = "Network ID should be a valid VPC self-link"
  }
}

# ============================================================================
# TEST: Invalid Network ID Format
# ============================================================================

run "invalid_network_id" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "vpc-dev"  # Not a self-link
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
  }

  expect_failures = [
    var.network_id,
  ]
}

# ============================================================================
# TEST: Valid Backup Retention Days - Minimum
# ============================================================================

run "valid_backup_retention_min" {
  command = plan

  variables {
    project_id            = "test-project-12345"
    region                = "asia-south1"
    network_id            = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id            = "test-cluster"
    primary_instance_id   = "test-primary"
    backup_retention_days = 1
  }

  assert {
    condition     = var.backup_retention_days >= 1 && var.backup_retention_days <= 35
    error_message = "Backup retention days should be within valid range"
  }
}

# ============================================================================
# TEST: Valid Backup Retention Days - Maximum
# ============================================================================

run "valid_backup_retention_max" {
  command = plan

  variables {
    project_id            = "test-project-12345"
    region                = "asia-south1"
    network_id            = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id            = "test-cluster"
    primary_instance_id   = "test-primary"
    backup_retention_days = 35
  }

  assert {
    condition     = var.backup_retention_days >= 1 && var.backup_retention_days <= 35
    error_message = "Backup retention days should be within valid range"
  }
}

# ============================================================================
# TEST: Invalid Backup Retention Days - Below Minimum
# ============================================================================

run "invalid_backup_retention_below_min" {
  command = plan

  variables {
    project_id            = "test-project-12345"
    region                = "asia-south1"
    network_id            = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id            = "test-cluster"
    primary_instance_id   = "test-primary"
    backup_retention_days = 0
  }

  expect_failures = [
    var.backup_retention_days,
  ]
}

# ============================================================================
# TEST: Invalid Backup Retention Days - Above Maximum
# ============================================================================

run "invalid_backup_retention_above_max" {
  command = plan

  variables {
    project_id            = "test-project-12345"
    region                = "asia-south1"
    network_id            = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id            = "test-cluster"
    primary_instance_id   = "test-primary"
    backup_retention_days = 36
  }

  expect_failures = [
    var.backup_retention_days,
  ]
}

# ============================================================================
# TEST: Valid Machine Type - Standard
# ============================================================================

run "valid_machine_type_standard" {
  command = plan

  variables {
    project_id                     = "test-project-12345"
    region                         = "asia-south1"
    network_id                     = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id                     = "test-cluster"
    primary_instance_id            = "test-primary"
    primary_instance_machine_type  = "db-standard-4"
  }

  assert {
    condition     = can(regex("^db-(standard|highmem|highcpu)-[0-9]+$", var.primary_instance_machine_type))
    error_message = "Machine type should be valid AlloyDB format"
  }
}

# ============================================================================
# TEST: Valid Machine Type - Highmem
# ============================================================================

run "valid_machine_type_highmem" {
  command = plan

  variables {
    project_id                     = "test-project-12345"
    region                         = "asia-south1"
    network_id                     = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id                     = "test-cluster"
    primary_instance_id            = "test-primary"
    primary_instance_machine_type  = "db-highmem-8"
  }

  assert {
    condition     = can(regex("^db-(standard|highmem|highcpu)-[0-9]+$", var.primary_instance_machine_type))
    error_message = "Machine type should be valid AlloyDB format"
  }
}

# ============================================================================
# TEST: Invalid Machine Type Format
# ============================================================================

run "invalid_machine_type" {
  command = plan

  variables {
    project_id                     = "test-project-12345"
    region                         = "asia-south1"
    network_id                     = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id                     = "test-cluster"
    primary_instance_id            = "test-primary"
    primary_instance_machine_type  = "n1-standard-4"  # Wrong format
  }

  expect_failures = [
    var.primary_instance_machine_type,
  ]
}

# ============================================================================
# TEST: Valid Backup Window Time Format
# ============================================================================

run "valid_backup_window_time" {
  command = plan

  variables {
    project_id               = "test-project-12345"
    region                   = "asia-south1"
    network_id               = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id               = "test-cluster"
    primary_instance_id      = "test-primary"
    backup_window_start_time = "03:30"
  }

  assert {
    condition     = can(regex("^([0-1][0-9]|2[0-3]):[0-5][0-9]$", var.backup_window_start_time))
    error_message = "Backup window time should be in HH:MM format"
  }
}

# ============================================================================
# TEST: Invalid Backup Window Time - Wrong Format
# ============================================================================

run "invalid_backup_window_time_format" {
  command = plan

  variables {
    project_id               = "test-project-12345"
    region                   = "asia-south1"
    network_id               = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id               = "test-cluster"
    primary_instance_id      = "test-primary"
    backup_window_start_time = "3:30"  # Missing leading zero
  }

  expect_failures = [
    var.backup_window_start_time,
  ]
}

# ============================================================================
# TEST: Invalid Backup Window Time - Out of Range
# ============================================================================

run "invalid_backup_window_time_range" {
  command = plan

  variables {
    project_id               = "test-project-12345"
    region                   = "asia-south1"
    network_id               = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id               = "test-cluster"
    primary_instance_id      = "test-primary"
    backup_window_start_time = "25:00"  # Invalid hour
  }

  expect_failures = [
    var.backup_window_start_time,
  ]
}

# ============================================================================
# TEST: Valid Read Pool Node Count - Minimum
# ============================================================================

run "valid_read_pool_node_count_min" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
    enable_read_pool    = true
    read_pool_node_count = 1
  }

  assert {
    condition     = var.read_pool_node_count >= 1 && var.read_pool_node_count <= 20
    error_message = "Read pool node count should be within valid range"
  }
}

# ============================================================================
# TEST: Valid Read Pool Node Count - Maximum
# ============================================================================

run "valid_read_pool_node_count_max" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
    enable_read_pool    = true
    read_pool_node_count = 20
  }

  assert {
    condition     = var.read_pool_node_count >= 1 && var.read_pool_node_count <= 20
    error_message = "Read pool node count should be within valid range"
  }
}

# ============================================================================
# TEST: Invalid Read Pool Node Count - Below Minimum
# ============================================================================

run "invalid_read_pool_node_count_below_min" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
    enable_read_pool    = true
    read_pool_node_count = 0
  }

  expect_failures = [
    var.read_pool_node_count,
  ]
}

# ============================================================================
# TEST: Invalid Read Pool Node Count - Above Maximum
# ============================================================================

run "invalid_read_pool_node_count_above_max" {
  command = plan

  variables {
    project_id          = "test-project-12345"
    region              = "asia-south1"
    network_id          = "projects/test-project-12345/global/networks/test-vpc"
    cluster_id          = "test-cluster"
    primary_instance_id = "test-primary"
    enable_read_pool    = true
    read_pool_node_count = 21
  }

  expect_failures = [
    var.read_pool_node_count,
  ]
}
