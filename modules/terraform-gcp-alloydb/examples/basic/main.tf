# Example: Basic AlloyDB Deployment for Development Environment
# This example demonstrates a minimal AlloyDB configuration for development/testing

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.0.0, < 6.0.0"
    }
  }
}

# Configure the Google Cloud Provider
provider "google" {
  project = var.project_id
  region  = var.region
}

# ============================================================================
# VARIABLES
# ============================================================================

variable "project_id" {
  description = "GCP project ID"
  type        = string
  default     = "my-gcp-project-dev"
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "asia-south1"
}

variable "network_name" {
  description = "VPC network name"
  type        = string
  default     = "vpc-dev"
}

# ============================================================================
# DATA SOURCES
# ============================================================================

# Reference existing VPC network
data "google_compute_network" "vpc" {
  name    = var.network_name
  project = var.project_id
}

# ============================================================================
# ALLOYDB MODULE - DEVELOPMENT CONFIGURATION
# ============================================================================

module "alloydb_dev" {
  source = "../../"  # Path to the module root

  # Required inputs
  project_id          = var.project_id
  region              = var.region
  network_id          = data.google_compute_network.vpc.id
  cluster_id          = "alloydb-dev-cluster"
  primary_instance_id = "alloydb-dev-primary"

  # Environment configuration
  environment      = "dev"
  cluster_type     = "PRIMARY"  # Single-zone for dev (cost optimization)
  database_version = "POSTGRES_14"

  # Instance configuration (smaller for dev)
  primary_instance_machine_type      = "db-standard-2"
  primary_instance_availability_type = "ZONAL"  # Single-zone for dev

  # Backup configuration (shorter retention for dev)
  enable_continuous_backup = true
  backup_retention_days    = 7
  backup_window_start_time = "20:30"

  # Read pool disabled for dev (cost optimization)
  enable_read_pool = false

  # Security (still enforced even in dev)
  enable_public_ip    = false  # Always false for security
  ssl_mode            = "ENCRYPTED_ONLY"
  deletion_protection = false  # Allow deletion in dev for easier cleanup

  # Monitoring
  enable_query_insights = true

  # Database flags for security
  database_flags = {
    "cloudsql.iam_authentication" = "on"
    "log_connections"             = "on"
    "log_disconnections"          = "on"
    "log_duration"                = "on"
  }

  # Labels for organization
  labels = {
    environment     = "dev"
    team            = "platform"
    cost_center     = "engineering"
    managed_by      = "terraform"
    example         = "basic"
    data_classification = "internal"
  }
}

# ============================================================================
# OUTPUTS
# ============================================================================

output "cluster_id" {
  description = "AlloyDB cluster ID"
  value       = module.alloydb_dev.cluster_id
}

output "cluster_name" {
  description = "AlloyDB cluster name"
  value       = module.alloydb_dev.cluster_name
}

output "primary_instance_ip" {
  description = "Primary instance private IP address"
  value       = module.alloydb_dev.primary_instance_ip_address
}

output "database_version" {
  description = "PostgreSQL version"
  value       = module.alloydb_dev.database_version
}

output "connection_string" {
  description = "PostgreSQL connection string (SENSITIVE)"
  value       = module.alloydb_dev.connection_string
  sensitive   = true
}

output "connection_name" {
  description = "AlloyDB connection name for Auth Proxy (SENSITIVE)"
  value       = module.alloydb_dev.primary_instance_connection_name
  sensitive   = true
}

# ============================================================================
# USAGE INSTRUCTIONS
# ============================================================================

# To deploy this example:
# 1. Ensure you have a VPC network named 'vpc-dev' (or update var.network_name)
# 2. Update var.project_id with your GCP project ID
# 3. Run: terraform init
# 4. Run: terraform plan
# 5. Run: terraform apply

# To connect to AlloyDB:
# 1. Use the connection_string output (retrieve with: terraform output -raw connection_string)
# 2. Use AlloyDB Auth Proxy for secure connections
# 3. Ensure your client has appropriate IAM permissions

# To destroy:
# Run: terraform destroy
