# Variables for GCP AlloyDB Terraform Module
# Module: terraform-gcp-alloydb
# Version: 1.0.0
# Cloud Provider: GCP
# Cloud Service: Google AlloyDB for PostgreSQL

# ============================================================================
# REQUIRED VARIABLES
# ============================================================================

variable "project_id" {
  description = "GCP project ID where AlloyDB will be deployed"
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "Project ID must be a valid GCP project ID format (6-30 characters, lowercase letters, numbers, hyphens)."
  }
}

variable "region" {
  description = "GCP region for AlloyDB deployment"
  type        = string

  validation {
    condition     = contains(["asia-south1", "us-central1", "europe-west1"], var.region)
    error_message = "Region must be one of the approved regions: asia-south1, us-central1, europe-west1."
  }
}

variable "network_id" {
  description = "VPC network ID for AlloyDB cluster (self-link format: projects/PROJECT_ID/global/networks/NETWORK_NAME)"
  type        = string

  validation {
    condition     = can(regex("^projects/[^/]+/global/networks/[^/]+$", var.network_id))
    error_message = "Network ID must be a valid VPC self-link format: projects/PROJECT_ID/global/networks/NETWORK_NAME."
  }
}

variable "cluster_id" {
  description = "Unique identifier for the AlloyDB cluster"
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,62}$", var.cluster_id))
    error_message = "Cluster ID must be 4-63 characters, start with lowercase letter, contain only lowercase letters, numbers, and hyphens."
  }
}

variable "primary_instance_id" {
  description = "Unique identifier for the primary AlloyDB instance"
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,62}$", var.primary_instance_id))
    error_message = "Primary instance ID must be 4-63 characters, start with lowercase letter, contain only lowercase letters, numbers, and hyphens."
  }
}

# ============================================================================
# OPTIONAL VARIABLES - ENVIRONMENT & CONFIGURATION
# ============================================================================

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be one of: dev, staging, prod."
  }
}

variable "cluster_type" {
  description = "AlloyDB cluster type (HIGHLY_AVAILABLE for HA, PRIMARY for single-zone)"
  type        = string
  default     = "HIGHLY_AVAILABLE"

  validation {
    condition     = contains(["HIGHLY_AVAILABLE", "PRIMARY"], var.cluster_type)
    error_message = "Cluster type must be either HIGHLY_AVAILABLE or PRIMARY."
  }
}

variable "database_version" {
  description = "PostgreSQL version for AlloyDB"
  type        = string
  default     = "POSTGRES_14"

  validation {
    condition     = contains(["POSTGRES_14", "POSTGRES_15"], var.database_version)
    error_message = "Database version must be either POSTGRES_14 or POSTGRES_15."
  }
}

# ============================================================================
# OPTIONAL VARIABLES - PRIMARY INSTANCE CONFIGURATION
# ============================================================================

variable "primary_instance_machine_type" {
  description = "Machine type for primary instance (e.g., db-standard-2, db-standard-4, db-highmem-2)"
  type        = string
  default     = "db-standard-2"

  validation {
    condition     = can(regex("^db-(standard|highmem|highcpu)-[0-9]+$", var.primary_instance_machine_type))
    error_message = "Machine type must be a valid AlloyDB machine type (e.g., db-standard-2, db-highmem-4, db-highcpu-8)."
  }
}

variable "primary_instance_availability_type" {
  description = "Availability type for primary instance (REGIONAL for HA, ZONAL for single-zone)"
  type        = string
  default     = "REGIONAL"

  validation {
    condition     = contains(["REGIONAL", "ZONAL"], var.primary_instance_availability_type)
    error_message = "Availability type must be either REGIONAL or ZONAL."
  }
}

# ============================================================================
# OPTIONAL VARIABLES - BACKUP & RECOVERY
# ============================================================================

variable "enable_continuous_backup" {
  description = "Enable continuous backups for point-in-time recovery (PITR)"
  type        = bool
  default     = true
}

variable "backup_retention_days" {
  description = "Number of days to retain automated backups (1-35 days)"
  type        = number
  default     = 14

  validation {
    condition     = var.backup_retention_days >= 1 && var.backup_retention_days <= 35
    error_message = "Backup retention days must be between 1 and 35."
  }
}

variable "backup_window_start_time" {
  description = "Backup window start time in HH:MM format (UTC)"
  type        = string
  default     = "20:30"

  validation {
    condition     = can(regex("^([0-1][0-9]|2[0-3]):[0-5][0-9]$", var.backup_window_start_time))
    error_message = "Backup window start time must be in HH:MM format (00:00 to 23:59)."
  }
}

# ============================================================================
# OPTIONAL VARIABLES - READ POOL CONFIGURATION
# ============================================================================

variable "enable_read_pool" {
  description = "Enable read pool for read scaling and load distribution"
  type        = bool
  default     = false
}

variable "read_pool_node_count" {
  description = "Number of read pool nodes (1-20)"
  type        = number
  default     = 1

  validation {
    condition     = var.read_pool_node_count >= 1 && var.read_pool_node_count <= 20
    error_message = "Read pool node count must be between 1 and 20."
  }
}

variable "read_pool_machine_type" {
  description = "Machine type for read pool instances"
  type        = string
  default     = "db-standard-2"

  validation {
    condition     = can(regex("^db-(standard|highmem|highcpu)-[0-9]+$", var.read_pool_machine_type))
    error_message = "Machine type must be a valid AlloyDB machine type (e.g., db-standard-2, db-highmem-4, db-highcpu-8)."
  }
}

# ============================================================================
# OPTIONAL VARIABLES - SECURITY & NETWORKING
# ============================================================================

variable "enable_public_ip" {
  description = "Enable public IP address (NOT RECOMMENDED for production, must be false for banking/financial compliance)"
  type        = bool
  default     = false

  validation {
    condition     = var.enable_public_ip == false
    error_message = "Public IP must be disabled (false) for banking and financial services compliance. Use Private Service Connect instead."
  }
}

variable "ssl_mode" {
  description = "SSL/TLS mode for connections (ENCRYPTED_ONLY recommended for production)"
  type        = string
  default     = "ENCRYPTED_ONLY"

  validation {
    condition     = contains(["ENCRYPTED_ONLY", "ALLOW_UNENCRYPTED_AND_ENCRYPTED"], var.ssl_mode)
    error_message = "SSL mode must be either ENCRYPTED_ONLY or ALLOW_UNENCRYPTED_AND_ENCRYPTED."
  }
}

variable "encryption_config" {
  description = "Customer-managed encryption key (CMEK) configuration. Provide KMS key name for CMEK, or null for Google-managed encryption."
  type = object({
    kms_key_name = optional(string)
  })
  default = null
}

# ============================================================================
# OPTIONAL VARIABLES - MONITORING & OBSERVABILITY
# ============================================================================

variable "enable_query_insights" {
  description = "Enable query insights for performance monitoring and troubleshooting"
  type        = bool
  default     = true
}

variable "database_flags" {
  description = "PostgreSQL database flags for configuration and security"
  type        = map(string)
  default = {
    "cloudsql.iam_authentication" = "on"
    "log_connections"             = "on"
    "log_disconnections"          = "on"
    "log_duration"                = "on"
  }
}

# ============================================================================
# OPTIONAL VARIABLES - LABELS & METADATA
# ============================================================================

variable "labels" {
  description = "Labels to apply to all AlloyDB resources (key-value pairs for organization and billing)"
  type        = map(string)
  default     = {}

  validation {
    condition     = alltrue([for k, v in var.labels : can(regex("^[a-z0-9_-]{1,63}$", k)) && can(regex("^[a-z0-9_-]{0,63}$", v))])
    error_message = "Label keys and values must contain only lowercase letters, numbers, underscores, and hyphens (max 63 characters)."
  }
}

# ============================================================================
# OPTIONAL VARIABLES - PROTECTION & LIFECYCLE
# ============================================================================

variable "deletion_protection" {
  description = "Enable deletion protection to prevent accidental deletion of the cluster"
  type        = bool
  default     = true
}

variable "initial_user" {
  description = "Initial database user configuration. Password should be managed via Secret Manager, not hardcoded."
  type = object({
    user     = string
    password = optional(string)
  })
  default   = null
  sensitive = true
}
