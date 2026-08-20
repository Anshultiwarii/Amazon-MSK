# Amazon MSK Terraform Module - Main Configuration
# Version: 1.0.0
# Cloud Provider: AWS
# Service: Amazon MSK (Managed Streaming for Apache Kafka)
# Terraform Provider: hashicorp/aws >= 5.0.0

# ============================================================================
# CLOUDWATCH LOG GROUP (for MSK broker logs)
# ============================================================================

resource "aws_cloudwatch_log_group" "msk_logs" {
  count = var.cloudwatch_logs_enabled ? 1 : 0

  name              = local.cloudwatch_log_group_name
  retention_in_days = 30 # 30 days retention for banking compliance

  kms_key_id = var.encryption_at_rest_kms_key_arn

  tags = merge(
    local.common_tags,
    {
      Name        = local.cloudwatch_log_group_name
      Description = "CloudWatch Log Group for MSK cluster: ${local.cluster_name_normalized}"
    }
  )
}

# ============================================================================
# MSK CONFIGURATION (Custom Kafka server properties)
# ============================================================================

resource "aws_msk_configuration" "custom" {
  count = var.configuration_name != null ? 1 : 0

  name              = local.configuration_name
  description       = "Custom MSK configuration for ${local.cluster_name_normalized}"
  kafka_versions    = [var.kafka_version]
  server_properties = local.default_kafka_server_properties

  lifecycle {
    create_before_destroy = true
  }
}

# ============================================================================
# AMAZON MSK CLUSTER
# ============================================================================

resource "aws_msk_cluster" "this" {
  cluster_name           = local.cluster_name_normalized
  kafka_version          = var.kafka_version
  number_of_broker_nodes = var.number_of_broker_nodes

  # --------------------------------------------------------------------------
  # BROKER NODE CONFIGURATION
  # --------------------------------------------------------------------------

  broker_node_group_info {
    instance_type   = var.broker_instance_type
    client_subnets  = var.subnet_ids
    security_groups = var.security_group_ids

    # Storage configuration
    storage_info {
      ebs_storage_info {
        volume_size = var.ebs_volume_size

        # Provisioned throughput (optional, for high-performance workloads)
        # provisioned_throughput {
        #   enabled           = true
        #   volume_throughput = 250
        # }
      }
    }

    # Connectivity configuration
    connectivity_info {
      public_access {
        type = var.public_access_enabled ? "SERVICE_PROVIDED_EIPS" : "DISABLED"
      }
    }
  }

  # --------------------------------------------------------------------------
  # ENCRYPTION CONFIGURATION (MANDATORY FOR BANKING)
  # --------------------------------------------------------------------------

  encryption_info {
    # Encryption at rest using KMS
    encryption_at_rest_kms_key_arn = var.encryption_at_rest_kms_key_arn

    # Encryption in transit
    encryption_in_transit {
      client_broker = var.encryption_in_transit_client_broker
      in_cluster    = var.encryption_in_transit_in_cluster
    }
  }

  # --------------------------------------------------------------------------
  # CLIENT AUTHENTICATION
  # --------------------------------------------------------------------------

  client_authentication {
    # SASL/IAM authentication (recommended for banking)
    dynamic "sasl" {
      for_each = var.client_authentication_sasl_iam_enabled || var.client_authentication_sasl_scram_enabled ? [1] : []
      content {
        iam   = var.client_authentication_sasl_iam_enabled
        scram = var.client_authentication_sasl_scram_enabled
      }
    }

    # TLS certificate-based authentication
    dynamic "tls" {
      for_each = length(var.client_authentication_tls_certificate_authority_arns) > 0 ? [1] : []
      content {
        certificate_authority_arns = var.client_authentication_tls_certificate_authority_arns
      }
    }

    # Unauthenticated access (NOT RECOMMENDED for banking)
    unauthenticated = var.client_authentication_unauthenticated_enabled
  }

  # --------------------------------------------------------------------------
  # KAFKA CONFIGURATION
  # --------------------------------------------------------------------------

  dynamic "configuration_info" {
    for_each = var.configuration_name != null ? [1] : []
    content {
      arn      = aws_msk_configuration.custom[0].arn
      revision = var.configuration_revision != null ? var.configuration_revision : aws_msk_configuration.custom[0].latest_revision
    }
  }

  # --------------------------------------------------------------------------
  # MONITORING & LOGGING
  # --------------------------------------------------------------------------

  enhanced_monitoring = var.enhanced_monitoring

  open_monitoring {
    prometheus {
      jmx_exporter {
        enabled_in_broker = var.jmx_exporter_enabled
      }
      node_exporter {
        enabled_in_broker = var.node_exporter_enabled
      }
    }
  }

  logging_info {
    broker_logs {
      # CloudWatch Logs
      dynamic "cloudwatch_logs" {
        for_each = var.cloudwatch_logs_enabled ? [1] : []
        content {
          enabled   = true
          log_group = aws_cloudwatch_log_group.msk_logs[0].name
        }
      }

      # Kinesis Data Firehose
      dynamic "firehose" {
        for_each = var.firehose_delivery_stream_name != null ? [1] : []
        content {
          enabled         = true
          delivery_stream = var.firehose_delivery_stream_name
        }
      }

      # S3 Logs
      dynamic "s3" {
        for_each = var.s3_logs_enabled && var.s3_logs_bucket != null ? [1] : []
        content {
          enabled = true
          bucket  = var.s3_logs_bucket
          prefix  = var.s3_logs_prefix
        }
      }
    }
  }

  # --------------------------------------------------------------------------
  # STORAGE MODE (LOCAL or TIERED)
  # --------------------------------------------------------------------------

  storage_mode = var.storage_mode

  # --------------------------------------------------------------------------
  # TAGS
  # --------------------------------------------------------------------------

  tags = local.common_tags

  # --------------------------------------------------------------------------
  # TIMEOUTS
  # --------------------------------------------------------------------------

  timeouts {
    create = var.timeouts.create
    update = var.timeouts.update
    delete = var.timeouts.delete
  }

  # --------------------------------------------------------------------------
  # LIFECYCLE
  # --------------------------------------------------------------------------

  lifecycle {
    # Prevent accidental deletion of production MSK clusters
    prevent_destroy = false # Set to true for production environments

    # Ignore changes to broker count during maintenance windows
    ignore_changes = [
      # number_of_broker_nodes, # Uncomment to prevent auto-scaling changes
    ]
  }
}

# ============================================================================
# SCRAM SECRET ASSOCIATION (if SASL/SCRAM is enabled)
# ============================================================================

# Note: SCRAM secrets must be created separately in AWS Secrets Manager
# and associated with the MSK cluster using aws_msk_scram_secret_association
# Example:
#
# resource "aws_msk_scram_secret_association" "this" {
#   count = var.client_authentication_sasl_scram_enabled ? 1 : 0
#
#   cluster_arn     = aws_msk_cluster.this.arn
#   secret_arn_list = var.scram_secret_arns
#
#   depends_on = [aws_msk_cluster.this]
# }

# ============================================================================
# VALIDATION CHECKS
# ============================================================================

# Validate encryption compliance for banking
check "encryption_compliance" {
  assert {
    condition     = local.encryption_compliant
    error_message = "Encryption settings do not meet banking compliance. TLS encryption is mandatory for client-broker and in-cluster communication."
  }
}

# Validate that broker nodes are evenly distributed across subnets
check "subnet_distribution" {
  assert {
    condition     = local.subnet_distribution_valid
    error_message = "Number of broker nodes (${var.number_of_broker_nodes}) must be a multiple of subnet count (${local.subnet_count}) for even distribution across availability zones."
  }
}

# Validate that at least one authentication method is enabled
check "authentication_enabled" {
  assert {
    condition     = local.authentication_enabled
    error_message = "At least one authentication method must be enabled (IAM, SCRAM, TLS, or unauthenticated). Unauthenticated access is NOT RECOMMENDED for banking environments."
  }
}

# Validate that logging is enabled for banking compliance
check "logging_enabled" {
  assert {
    condition     = local.logging_enabled
    error_message = "At least one logging destination must be enabled (CloudWatch, S3, or Firehose) for banking compliance and audit requirements."
  }
}

# Validate that public access is disabled for banking environments
check "public_access_disabled" {
  assert {
    condition     = !var.public_access_enabled || var.environment != "production"
    error_message = "Public access must be disabled for production banking environments. Use private networking with VPN or Direct Connect."
  }
}
