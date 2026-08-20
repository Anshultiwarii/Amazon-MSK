# Amazon MSK Terraform Module - Outputs
# Version: 1.0.0
# Cloud Provider: AWS
# Service: Amazon MSK (Managed Streaming for Apache Kafka)

# ============================================================================
# CLUSTER IDENTIFICATION
# ============================================================================

output "cluster_arn" {
  description = "Amazon Resource Name (ARN) of the MSK cluster."
  value       = aws_msk_cluster.this.arn
}

output "cluster_name" {
  description = "Name of the MSK cluster."
  value       = aws_msk_cluster.this.cluster_name
}

output "cluster_id" {
  description = "Unique identifier of the MSK cluster."
  value       = aws_msk_cluster.this.id
}

# ============================================================================
# CONNECTION ENDPOINTS
# ============================================================================

output "bootstrap_brokers" {
  description = "Comma-separated list of bootstrap broker endpoints (PLAINTEXT). Use with caution in banking environments."
  value       = try(aws_msk_cluster.this.bootstrap_brokers, "")
  sensitive   = false
}

output "bootstrap_brokers_tls" {
  description = "Comma-separated list of bootstrap broker endpoints using TLS encryption. RECOMMENDED for banking."
  value       = try(aws_msk_cluster.this.bootstrap_brokers_tls, "")
  sensitive   = false
}

output "bootstrap_brokers_sasl_iam" {
  description = "Comma-separated list of bootstrap broker endpoints for SASL/IAM authentication. RECOMMENDED for banking."
  value       = try(aws_msk_cluster.this.bootstrap_brokers_sasl_iam, "")
  sensitive   = false
}

output "bootstrap_brokers_sasl_scram" {
  description = "Comma-separated list of bootstrap broker endpoints for SASL/SCRAM authentication."
  value       = try(aws_msk_cluster.this.bootstrap_brokers_sasl_scram, "")
  sensitive   = false
}

output "bootstrap_brokers_public_tls" {
  description = "Comma-separated list of public bootstrap broker endpoints using TLS. Only available if public access is enabled."
  value       = try(aws_msk_cluster.this.bootstrap_brokers_public_tls, "")
  sensitive   = false
}

output "bootstrap_brokers_public_sasl_iam" {
  description = "Comma-separated list of public bootstrap broker endpoints for SASL/IAM. Only available if public access is enabled."
  value       = try(aws_msk_cluster.this.bootstrap_brokers_public_sasl_iam, "")
  sensitive   = false
}

output "bootstrap_brokers_public_sasl_scram" {
  description = "Comma-separated list of public bootstrap broker endpoints for SASL/SCRAM. Only available if public access is enabled."
  value       = try(aws_msk_cluster.this.bootstrap_brokers_public_sasl_scram, "")
  sensitive   = false
}

# ============================================================================
# ZOOKEEPER ENDPOINTS
# ============================================================================

output "zookeeper_connect_string" {
  description = "Comma-separated list of ZooKeeper connection endpoints."
  value       = try(aws_msk_cluster.this.zookeeper_connect_string, "")
  sensitive   = false
}

output "zookeeper_connect_string_tls" {
  description = "Comma-separated list of ZooKeeper connection endpoints using TLS."
  value       = try(aws_msk_cluster.this.zookeeper_connect_string_tls, "")
  sensitive   = false
}

# ============================================================================
# CLUSTER METADATA
# ============================================================================

output "current_version" {
  description = "Current version of the MSK cluster configuration."
  value       = aws_msk_cluster.this.current_version
}

output "kafka_version" {
  description = "Apache Kafka version running on the MSK cluster."
  value       = aws_msk_cluster.this.kafka_version
}

output "number_of_broker_nodes" {
  description = "Number of broker nodes in the MSK cluster."
  value       = aws_msk_cluster.this.number_of_broker_nodes
}

# ============================================================================
# SECURITY CONFIGURATION
# ============================================================================

output "encryption_at_rest_kms_key_arn" {
  description = "ARN of the KMS key used for encryption at rest."
  value       = try(aws_msk_cluster.this.encryption_info[0].encryption_at_rest_kms_key_arn, null)
  sensitive   = false
}

output "encryption_in_transit_client_broker" {
  description = "Encryption setting for data in transit between clients and brokers."
  value       = try(aws_msk_cluster.this.encryption_info[0].encryption_in_transit[0].client_broker, null)
}

output "encryption_in_transit_in_cluster" {
  description = "Whether encryption is enabled for data in transit between brokers."
  value       = try(aws_msk_cluster.this.encryption_info[0].encryption_in_transit[0].in_cluster, null)
}

# ============================================================================
# NETWORKING
# ============================================================================

output "subnet_ids" {
  description = "List of subnet IDs where MSK brokers are deployed."
  value       = var.subnet_ids
}

output "security_group_ids" {
  description = "List of security group IDs attached to MSK brokers."
  value       = var.security_group_ids
}

output "vpc_id" {
  description = "VPC ID where the MSK cluster is deployed."
  value       = var.vpc_id
}

# ============================================================================
# MONITORING & LOGGING
# ============================================================================

output "cloudwatch_log_group_name" {
  description = "CloudWatch Log Group name for MSK broker logs."
  value       = var.cloudwatch_logs_enabled ? (var.cloudwatch_log_group_name != null ? var.cloudwatch_log_group_name : aws_cloudwatch_log_group.msk_logs[0].name) : null
}

output "cloudwatch_log_group_arn" {
  description = "ARN of the CloudWatch Log Group for MSK broker logs."
  value       = var.cloudwatch_logs_enabled ? aws_cloudwatch_log_group.msk_logs[0].arn : null
}

output "enhanced_monitoring_level" {
  description = "Enhanced monitoring level configured for the MSK cluster."
  value       = var.enhanced_monitoring
}

# ============================================================================
# STORAGE
# ============================================================================

output "ebs_volume_size" {
  description = "Size of EBS volume (in GB) attached to each broker node."
  value       = var.ebs_volume_size
}

output "storage_mode" {
  description = "Storage mode configured for the MSK cluster (LOCAL or TIERED)."
  value       = var.storage_mode
}

# ============================================================================
# TAGS
# ============================================================================

output "tags" {
  description = "Map of tags applied to the MSK cluster and related resources."
  value       = local.common_tags
}

output "environment" {
  description = "Environment name where the MSK cluster is deployed."
  value       = var.environment
}

output "cost_center" {
  description = "Cost center identifier for billing and chargeback."
  value       = var.cost_center
}

output "owner" {
  description = "Owner/team responsible for the MSK cluster."
  value       = var.owner
}

output "compliance_framework" {
  description = "Compliance framework applicable to this MSK cluster."
  value       = var.compliance_framework
}

# ============================================================================
# AUTHENTICATION
# ============================================================================

output "iam_authentication_enabled" {
  description = "Whether IAM authentication is enabled for the MSK cluster."
  value       = var.client_authentication_sasl_iam_enabled
}

output "scram_authentication_enabled" {
  description = "Whether SASL/SCRAM authentication is enabled for the MSK cluster."
  value       = var.client_authentication_sasl_scram_enabled
}

output "tls_authentication_enabled" {
  description = "Whether TLS certificate-based authentication is enabled for the MSK cluster."
  value       = length(var.client_authentication_tls_certificate_authority_arns) > 0
}

# ============================================================================
# KAFKA CONFIGURATION
# ============================================================================

output "configuration_arn" {
  description = "ARN of the MSK configuration applied to the cluster."
  value       = var.configuration_name != null ? aws_msk_configuration.custom[0].arn : null
}

output "configuration_name" {
  description = "Name of the MSK configuration applied to the cluster."
  value       = var.configuration_name
}

output "configuration_revision" {
  description = "Revision number of the MSK configuration."
  value       = var.configuration_name != null ? aws_msk_configuration.custom[0].latest_revision : null
}

# ============================================================================
# MODULE METADATA
# ============================================================================

output "module_version" {
  description = "Version of the Amazon MSK Terraform module."
  value       = "1.0.0"
}

output "terraform_provider_version" {
  description = "AWS provider version constraint used by this module."
  value       = ">= 5.0.0, < 6.0.0"
}
