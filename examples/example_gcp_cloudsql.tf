# Example GCP Cloud SQL Terraform configuration for testing Review Agent
# This example intentionally contains violations to demonstrate the Review Agent's capabilities

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
}

variable "environment" {
  description = "Environment name"
  type        = string
}

variable "API_KEY" {  # Naming violation - should be lowercase_with_underscores
  type = string
  # Missing description - DOCUMENTATION VIOLATION
}

resource "google_sql_database_instance" "postgres_instance" {
  name             = "${var.environment}-postgres-instance"
  database_version = "POSTGRES_14"
  region           = var.region
  project          = var.project_id

  settings {
    tier = "db-f1-micro"
    
    backup_configuration {
      enabled            = true
      start_time         = "03:00"
      point_in_time_recovery_enabled = false  # Should be enabled - POLICY VIOLATION
      # binary_log_enabled missing for MySQL - would be a violation
    }
    
    ip_configuration {
      ipv4_enabled    = true  # Public IP enabled - SECURITY VIOLATION
      # private_network missing - SECURITY VIOLATION
      
      authorized_networks {
        name  = "allow-all"
        value = "0.0.0.0/0"  # Allows all IPs - CRITICAL SECURITY VIOLATION
      }
    }
    
    # Missing encryption configuration - SECURITY VIOLATION
    # disk_encryption_configuration {
    #   kms_key_name = var.kms_key_name
    # }
  }

  # Missing labels - METADATA VIOLATION
  # labels = {
  #   cost_center   = "..."
  #   business_unit = "..."
  #   environment   = var.environment
  #   owner         = "..."
  #   application   = "..."
  #   project       = "..."
  #   managed_by    = "terraform"
  # }
}

resource "google_sql_database" "app_database" {
  name     = "application_db"
  instance = google_sql_database_instance.postgres_instance.name
}

resource "google_sql_user" "db_user" {
  name     = "app_user"
  instance = google_sql_database_instance.postgres_instance.name
  password = "hardcoded-password-123"  # Hardcoded password - CRITICAL SECURITY VIOLATION
}

output "instance_connection_name" {
  description = "Connection name for Cloud SQL instance"
  value       = google_sql_database_instance.postgres_instance.connection_name
}

output "public_ip" {
  # Missing description - DOCUMENTATION VIOLATION
  value = google_sql_database_instance.postgres_instance.public_ip_address
}

output "db" {
  description = "test"  # Meaningless description - DOCUMENTATION VIOLATION
  value       = google_sql_database.app_database.name
}
