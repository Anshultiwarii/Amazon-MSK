# Amazon MSK Terraform Module - Input Variables
# Version: 1.0.0
# Cloud Provider: AWS
# Service: Amazon MSK (Managed Streaming for Apache Kafka)

# ============================================================================
# REQUIRED VARIABLES
# ============================================================================

variable "cluster_name" {
  description = "Name of the MSK cluster. Must be unique within the AWS account and region."
  type        = string

  validation {
    condition     = can(regex("^[a-zA-Z0-9-]{1,64}$", var.cluster_name))
    error_message = "Cluster name must be 1-64 characters, alphanumeric and hyphens only."
  }
}

variable "kafka_version" {
  description = "Apache Kafka version for the MSK cluster (e.g., 3.5.1, 3.4.0, 2.8.1)."
  type        = string

  validation {
    condition     = can(regex("^[0-9]+\\.[0-9]+\\.[0-9]+$", var.kafka_version))
    error_message = "Kafka version must be in semantic version format (e.g., 3.5.1)."
  }
}

variable "number_of_broker_nodes" {
  description = "Number of broker nodes in the MSK cluster. Must be a multiple of the number of availability zones."
  type        = number

  validation {
    condition     = var.number_of_broker_nodes >= 3 && var.number_of_broker_nodes <= 30
    error_message = "Number of broker nodes must be between 3 and 30 for production workloads."
  }
}

variable "broker_instance_type" {
  description = "EC2 instance type for MSK brokers (e.g., kafka.m5.large, kafka.m5.xlarge)."
  type        = string

  validation {
    condition     = can(regex("^kafka\\.(m5|m7g|t3)\\.(large|xlarge|2xlarge|4xlarge|8xlarge|12xlarge|16xlarge|24xlarge)$", var.broker_instance_type))
    error_message = "Broker instance type must be a valid MSK instance type (kafka.m5.*, kafka.m7g.*, kafka.t3.*)."
  }
}

variable "subnet_ids" {
  description = "List of subnet IDs for MSK brokers. Must span at least 2 availability zones for high availability."
  type        = list(string)

  validation {
    condition     = length(var.subnet_ids) >= 2 && length(var.subnet_ids) <= 3
    error_message = "Must provide 2-3 subnet IDs across different availability zones."
  }
}

variable "security_group_ids" {
  description = "List of security group IDs to attach to MSK brokers for network access control."
  type        = list(string)

  validation {
    condition     = length(var.security_group_ids) >= 1 && length(var.security_group_ids) <= 5
    error_message = "Must provide 1-5 security group IDs."
  }
}

# ============================================================================
# STORAGE CONFIGURATION
# ============================================================================

variable "ebs_volume_size" {
  description = "Size of EBS volume (in GB) attached to each broker node."
  type        = number
  default     = 1000

  validation {
    condition     = var.ebs_volume_size >= 100 && var.ebs_volume_size <= 16384
    error_message = "EBS volume size must be between 100 GB and 16384 GB (16 TB)."
  }
}

variable "storage_mode" {
  description = "Storage mode for the cluster. Valid values: LOCAL or TIERED."
  type        = string
  default     = "LOCAL"

  validation {
    condition     = contains(["LOCAL", "TIERED"], var.storage_mode)
    error_message = "Storage mode must be either LOCAL or TIERED."
  }
}

# ============================================================================
# ENCRYPTION CONFIGURATION (MANDATORY FOR BANKING)
# ============================================================================

variable "encryption_at_rest_kms_key_arn" {
  description = "ARN of KMS key for encryption at rest. Required for banking compliance."
  type        = string
  default     = null

  validation {
    condition     = var.encryption_at_rest_kms_key_arn == null || can(regex("^arn:aws:kms:[a-z0-9-]+:[0-9]{12}:key/[a-f0-9-]+$", var.encryption_at_rest_kms_key_arn))
    error_message = "KMS key ARN must be valid AWS KMS key ARN format."
  }
}

variable "encryption_in_transit_client_broker" {
  description = "Encryption setting for data in transit between clients and brokers. Valid values: TLS, TLS_PLAINTEXT, PLAINTEXT."
  type        = string
  default     = "TLS"

  validation {
    condition     = contains(["TLS", "TLS_PLAINTEXT", "PLAINTEXT"], var.encryption_in_transit_client_broker)
    error_message = "Client-broker encryption must be TLS, TLS_PLAINTEXT, or PLAINTEXT. TLS is required for banking."
  }
}

variable "encryption_in_transit_in_cluster" {
  description = "Enable encryption for data in transit between brokers. Required for banking compliance."
  type        = bool
  default     = true
}

# ============================================================================
# AUTHENTICATION & AUTHORIZATION
# ============================================================================

variable "client_authentication_sasl_iam_enabled" {
  description = "Enable IAM authentication for MSK cluster access."
  type        = bool
  default     = true
}

variable "client_authentication_sasl_scram_enabled" {
  description = "Enable SASL/SCRAM authentication for MSK cluster access."
  type        = bool
  default     = false
}

variable "client_authentication_tls_certificate_authority_arns" {
  description = "List of ACM Certificate Authority ARNs for TLS client authentication."
  type        = list(string)
  default     = []
}

variable "client_authentication_unauthenticated_enabled" {
  description = "Allow unauthenticated access. NOT RECOMMENDED for banking environments."
  type        = bool
  default     = false
}

# ============================================================================
# LOGGING CONFIGURATION (MANDATORY FOR BANKING)
# ============================================================================

variable "cloudwatch_logs_enabled" {
  description = "Enable CloudWatch Logs for broker logs."
  type        = bool
  default     = true
}

variable "cloudwatch_log_group_name" {
  description = "CloudWatch Log Group name for MSK broker logs. Auto-generated if not provided."
  type        = string
  default     = null
}

variable "firehose_delivery_stream_name" {
  description = "Kinesis Data Firehose delivery stream name for broker logs."
  type        = string
  default     = null
}

variable "s3_logs_enabled" {
  description = "Enable S3 logging for broker logs."
  type        = bool
  default     = false
}

variable "s3_logs_bucket" {
  description = "S3 bucket name for MSK broker logs."
  type        = string
  default     = null
}

variable "s3_logs_prefix" {
  description = "S3 key prefix for MSK broker logs."
  type        = string
  default     = "msk-logs/"
}

# ============================================================================
# MONITORING & OBSERVABILITY
# ============================================================================

variable "enhanced_monitoring" {
  description = "Enhanced monitoring level. Valid values: DEFAULT, PER_BROKER, PER_TOPIC_PER_BROKER, PER_TOPIC_PER_PARTITION."
  type        = string
  default     = "PER_BROKER"

  validation {
    condition     = contains(["DEFAULT", "PER_BROKER", "PER_TOPIC_PER_BROKER", "PER_TOPIC_PER_PARTITION"], var.enhanced_monitoring)
    error_message = "Enhanced monitoring must be DEFAULT, PER_BROKER, PER_TOPIC_PER_BROKER, or PER_TOPIC_PER_PARTITION."
  }
}

variable "jmx_exporter_enabled" {
  description = "Enable Prometheus JMX Exporter for metrics."
  type        = bool
  default     = true
}

variable "node_exporter_enabled" {
  description = "Enable Prometheus Node Exporter for system metrics."
  type        = bool
  default     = true
}

# ============================================================================
# KAFKA CONFIGURATION
# ============================================================================

variable "configuration_name" {
  description = "Name of custom MSK configuration. If not provided, AWS default configuration is used."
  type        = string
  default     = null
}

variable "configuration_revision" {
  description = "Revision number of the MSK configuration."
  type        = number
  default     = null
}

variable "auto_create_topics_enable" {
  description = "Enable automatic topic creation. NOT RECOMMENDED for production banking environments."
  type        = bool
  default     = false
}

variable "default_replication_factor" {
  description = "Default replication factor for automatically created topics."
  type        = number
  default     = 3

  validation {
    condition     = var.default_replication_factor >= 2 && var.default_replication_factor <= 5
    error_message = "Replication factor must be between 2 and 5."
  }
}

variable "min_insync_replicas" {
  description = "Minimum number of in-sync replicas required for producer writes."
  type        = number
  default     = 2

  validation {
    condition     = var.min_insync_replicas >= 1 && var.min_insync_replicas <= 5
    error_message = "Min in-sync replicas must be between 1 and 5."
  }
}

variable "num_partitions" {
  description = "Default number of partitions for automatically created topics."
  type        = number
  default     = 3

  validation {
    condition     = var.num_partitions >= 1 && var.num_partitions <= 100
    error_message = "Number of partitions must be between 1 and 100."
  }
}

# ============================================================================
# TAGGING (MANDATORY FOR BANKING)
# ============================================================================

variable "tags" {
  description = "Map of tags to apply to all MSK resources. Must include mandatory banking tags: Environment, CostCenter, Owner, Compliance."
  type        = map(string)
  default     = {}

  validation {
    condition     = alltrue([for k in keys(var.tags) : can(regex("^[a-zA-Z0-9_-]+$", k))])
    error_message = "Tag keys must contain only alphanumeric characters, hyphens, and underscores."
  }
}

variable "environment" {
  description = "Environment name (e.g., dev, staging, production). Used for tagging and naming."
  type        = string

  validation {
    condition     = contains(["dev", "staging", "production", "uat", "qa"], var.environment)
    error_message = "Environment must be one of: dev, staging, production, uat, qa."
  }
}

variable "cost_center" {
  description = "Cost center identifier for billing and chargeback. Mandatory for banking compliance."
  type        = string

  validation {
    condition     = can(regex("^[A-Z0-9]{4,10}$", var.cost_center))
    error_message = "Cost center must be 4-10 uppercase alphanumeric characters."
  }
}

variable "owner" {
  description = "Owner/team responsible for the MSK cluster. Mandatory for banking compliance."
  type        = string

  validation {
    condition     = length(var.owner) >= 3 && length(var.owner) <= 50
    error_message = "Owner must be 3-50 characters."
  }
}

variable "compliance_framework" {
  description = "Compliance framework applicable to this MSK cluster (e.g., PCI-DSS, SOC2, GDPR)."
  type        = string
  default     = "PCI-DSS"

  validation {
    condition     = contains(["PCI-DSS", "SOC2", "GDPR", "HIPAA", "ISO27001"], var.compliance_framework)
    error_message = "Compliance framework must be one of: PCI-DSS, SOC2, GDPR, HIPAA, ISO27001."
  }
}

# ============================================================================
# ADVANCED CONFIGURATION
# ============================================================================

variable "public_access_enabled" {
  description = "Enable public access to MSK cluster. NOT RECOMMENDED for banking environments."
  type        = bool
  default     = false
}

variable "vpc_id" {
  description = "VPC ID where MSK cluster will be deployed. Used for validation and tagging."
  type        = string

  validation {
    condition     = can(regex("^vpc-[a-f0-9]{8,17}$", var.vpc_id))
    error_message = "VPC ID must be valid AWS VPC ID format (vpc-xxxxxxxx)."
  }
}

variable "timeouts" {
  description = "Terraform resource timeouts for MSK cluster operations."
  type = object({
    create = optional(string, "120m")
    update = optional(string, "120m")
    delete = optional(string, "90m")
  })
  default = {
    create = "120m"
    update = "120m"
    delete = "90m"
  }
}
