# Main Terraform Configuration for GCP AlloyDB Module
# Module: terraform-gcp-alloydb
# Version: 1.0.0
# Cloud Provider: GCP
# Cloud Service: Google AlloyDB for PostgreSQL

# ============================================================================
# RANDOM PASSWORD GENERATION (if initial_user is provided without password)
# ============================================================================

resource "random_password" "initial_user_password" {
  count = var.initial_user != null && var.initial_user.password == null ? 1 : 0

  length  = 32
  special = true
  # Exclude characters that might cause issues in connection strings
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

# ============================================================================
# ALLOYDB CLUSTER
# ============================================================================

resource "google_alloydb_cluster" "main" {
  cluster_id   = var.cluster_id
  location     = var.region
  project      = var.project_id
  network      = var.network_id
  cluster_type = var.cluster_type

  # Database version (PostgreSQL 14 or 15)
  database_version = var.database_version

  # Labels for organization and compliance
  labels = local.labels

  # Deletion protection (enabled by default for production safety)
  deletion_policy = var.deletion_protection ? "PREVENT_DESTROY" : "DELETE"

  # Initial user configuration (optional)
  dynamic "initial_user" {
    for_each = var.initial_user != null ? [1] : []
    content {
      user     = var.initial_user.user
      password = var.initial_user.password != null ? var.initial_user.password : random_password.initial_user_password[0].result
    }
  }

  # Continuous backup configuration
  dynamic "continuous_backup_config" {
    for_each = var.enable_continuous_backup ? [1] : []
    content {
      enabled = true
      recovery_window_days = var.backup_retention_days
      
      # Encryption configuration for backups
      dynamic "encryption_config" {
        for_each = var.encryption_config != null && var.encryption_config.kms_key_name != null ? [1] : []
        content {
          kms_key_name = var.encryption_config.kms_key_name
        }
      }
    }
  }

  # Customer-managed encryption key (CMEK) configuration
  dynamic "encryption_config" {
    for_each = var.encryption_config != null && var.encryption_config.kms_key_name != null ? [1] : []
    content {
      kms_key_name = var.encryption_config.kms_key_name
    }
  }

  # Automated backup policy
  automated_backup_policy {
    enabled = var.enable_continuous_backup
    
    # Backup window configuration
    dynamic "weekly_schedule" {
      for_each = var.enable_continuous_backup ? [1] : []
      content {
        start_times {
          hours   = tonumber(split(":", var.backup_window_start_time)[0])
          minutes = tonumber(split(":", var.backup_window_start_time)[1])
        }
        days_of_week = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]
      }
    }
    
    # Backup retention
    backup_window = "3600s"  # 1 hour backup window
    
    # Encryption for automated backups
    dynamic "encryption_config" {
      for_each = var.encryption_config != null && var.encryption_config.kms_key_name != null ? [1] : []
      content {
        kms_key_name = var.encryption_config.kms_key_name
      }
    }
  }

  # Lifecycle management
  lifecycle {
    # Prevent accidental deletion if deletion_protection is enabled
    prevent_destroy = false  # Managed via deletion_policy instead
    
    # Ignore changes to initial_user password after creation
    ignore_changes = [
      initial_user[0].password
    ]
  }
}

# ============================================================================
# PRIMARY ALLOYDB INSTANCE
# ============================================================================

resource "google_alloydb_instance" "primary" {
  cluster       = google_alloydb_cluster.main.name
  instance_id   = var.primary_instance_id
  instance_type = "PRIMARY"
  
  # Machine configuration
  machine_config {
    cpu_count = tonumber(regex("-(\\d+)$", var.primary_instance_machine_type)[0])
  }

  # Availability configuration
  availability_type = var.primary_instance_availability_type

  # Labels
  labels = merge(
    local.labels,
    {
      instance_type = "primary"
      instance_role = "read-write"
    }
  )

  # Database flags for security and compliance
  database_flags = local.database_flags

  # Query insights configuration
  dynamic "query_insights_config" {
    for_each = var.enable_query_insights ? [1] : []
    content {
      query_string_length     = 1024
      record_application_tags = true
      record_client_address   = true
      query_plans_per_minute  = 5
    }
  }

  # Client connection configuration
  client_connection_config {
    require_connectors = false
    ssl_config {
      ssl_mode = var.ssl_mode
    }
  }

  # Lifecycle management
  lifecycle {
    # Prevent accidental deletion
    prevent_destroy = false
  }

  depends_on = [
    google_alloydb_cluster.main
  ]
}

# ============================================================================
# READ POOL INSTANCE (Optional - for read scaling)
# ============================================================================

resource "google_alloydb_instance" "read_pool" {
  count = var.enable_read_pool ? 1 : 0

  cluster       = google_alloydb_cluster.main.name
  instance_id   = local.read_pool_instance_name
  instance_type = "READ_POOL"
  
  # Machine configuration
  machine_config {
    cpu_count = tonumber(regex("-(\\d+)$", var.read_pool_machine_type)[0])
  }

  # Read pool configuration
  read_pool_config {
    node_count = var.read_pool_node_count
  }

  # Labels
  labels = merge(
    local.labels,
    {
      instance_type = "read-pool"
      instance_role = "read-only"
      node_count    = tostring(var.read_pool_node_count)
    }
  )

  # Database flags (same as primary for consistency)
  database_flags = local.database_flags

  # Query insights configuration
  dynamic "query_insights_config" {
    for_each = var.enable_query_insights ? [1] : []
    content {
      query_string_length     = 1024
      record_application_tags = true
      record_client_address   = true
      query_plans_per_minute  = 5
    }
  }

  # Client connection configuration
  client_connection_config {
    require_connectors = false
    ssl_config {
      ssl_mode = var.ssl_mode
    }
  }

  depends_on = [
    google_alloydb_cluster.main,
    google_alloydb_instance.primary
  ]
}

# ============================================================================
# PRIVATE SERVICE CONNECT (PSC) CONFIGURATION
# ============================================================================
# Note: AlloyDB automatically creates Private Service Connect endpoints
# when deployed in a VPC. The network_id parameter in the cluster resource
# handles this configuration. No additional PSC resources are needed.

# ============================================================================
# CLOUD MONITORING ALERT POLICY (Optional - for production monitoring)
# ============================================================================

resource "google_monitoring_alert_policy" "alloydb_cpu_utilization" {
  count = var.environment == "prod" ? 1 : 0

  display_name = "AlloyDB ${var.cluster_id} - High CPU Utilization"
  project      = var.project_id
  
  combiner = "OR"
  
  conditions {
    display_name = "CPU Utilization > 80%"
    
    condition_threshold {
      filter          = "resource.type = \"alloydb.googleapis.com/Instance\" AND resource.labels.cluster_id = \"${var.cluster_id}\" AND metric.type = \"alloydb.googleapis.com/instance/cpu/utilization\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
  
  notification_channels = []
  
  alert_strategy {
    auto_close = "1800s"
  }
  
  user_labels = local.labels
}

resource "google_monitoring_alert_policy" "alloydb_memory_utilization" {
  count = var.environment == "prod" ? 1 : 0

  display_name = "AlloyDB ${var.cluster_id} - High Memory Utilization"
  project      = var.project_id
  
  combiner = "OR"
  
  conditions {
    display_name = "Memory Utilization > 85%"
    
    condition_threshold {
      filter          = "resource.type = \"alloydb.googleapis.com/Instance\" AND resource.labels.cluster_id = \"${var.cluster_id}\" AND metric.type = \"alloydb.googleapis.com/instance/memory/utilization\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.85
      
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
  
  notification_channels = []
  
  alert_strategy {
    auto_close = "1800s"
  }
  
  user_labels = local.labels
}

resource "google_monitoring_alert_policy" "alloydb_disk_utilization" {
  count = var.environment == "prod" ? 1 : 0

  display_name = "AlloyDB ${var.cluster_id} - High Disk Utilization"
  project      = var.project_id
  
  combiner = "OR"
  
  conditions {
    display_name = "Disk Utilization > 80%"
    
    condition_threshold {
      filter          = "resource.type = \"alloydb.googleapis.com/Instance\" AND resource.labels.cluster_id = \"${var.cluster_id}\" AND metric.type = \"alloydb.googleapis.com/instance/disk/utilization\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }
  
  notification_channels = []
  
  alert_strategy {
    auto_close = "1800s"
  }
  
  user_labels = local.labels
}
