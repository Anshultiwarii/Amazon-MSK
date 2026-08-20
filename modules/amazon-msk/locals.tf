# Amazon MSK Terraform Module - Local Values
# Version: 1.0.0
# Cloud Provider: AWS
# Service: Amazon MSK (Managed Streaming for Apache Kafka)

locals {
  # ============================================================================
  # NAMING CONVENTIONS
  # ============================================================================

  # Cluster name with environment suffix (if not already included)
  cluster_name_normalized = can(regex("-(dev|staging|production|uat|qa)$", var.cluster_name)) ? var.cluster_name : "${var.cluster_name}-${var.environment}"

  # CloudWatch Log Group name (auto-generated if not provided)
  cloudwatch_log_group_name = var.cloudwatch_log_group_name != null ? var.cloudwatch_log_group_name : "/aws/msk/${local.cluster_name_normalized}"

  # Configuration name (auto-generated if custom configuration is needed)
  configuration_name = var.configuration_name != null ? var.configuration_name : "${local.cluster_name_normalized}-config"

  # ============================================================================
  # MANDATORY TAGS (BANKING COMPLIANCE)
  # ============================================================================

  # Mandatory tags required for all banking infrastructure
  mandatory_tags = {
    Name              = local.cluster_name_normalized
    Environment       = var.environment
    CostCenter        = var.cost_center
    Owner             = var.owner
    ComplianceFramework = var.compliance_framework
    ManagedBy         = "Terraform"
    Service           = "Amazon-MSK"
    CloudProvider     = "AWS"
  }

  # Merge user-provided tags with mandatory tags (mandatory tags take precedence)
  common_tags = merge(
    var.tags,
    local.mandatory_tags
  )

  # ============================================================================
  # KAFKA CONFIGURATION
  # ============================================================================

  # Default Kafka server properties (banking-compliant defaults)
  default_kafka_server_properties = <<-EOT
    # Automatic topic creation (disabled for production banking)
    auto.create.topics.enable = ${var.auto_create_topics_enable}
    
    # Default replication factor for automatically created topics
    default.replication.factor = ${var.default_replication_factor}
    
    # Minimum in-sync replicas required for producer writes
    min.insync.replicas = ${var.min_insync_replicas}
    
    # Default number of partitions for automatically created topics
    num.partitions = ${var.num_partitions}
    
    # Log retention (7 days default for banking compliance)
    log.retention.hours = 168
    
    # Log segment size (1 GB)
    log.segment.bytes = 1073741824
    
    # Enable log compression (recommended for banking workloads)
    compression.type = producer
    
    # Maximum message size (10 MB)
    message.max.bytes = 10485760
    
    # Replica lag time (30 seconds)
    replica.lag.time.max.ms = 30000
    
    # Socket send/receive buffer sizes
    socket.send.buffer.bytes = 102400
    socket.receive.buffer.bytes = 102400
    socket.request.max.bytes = 104857600
    
    # Number of network threads
    num.network.threads = 8
    
    # Number of I/O threads
    num.io.threads = 8
    
    # Enable delete topic (disabled for production banking)
    delete.topic.enable = false
    
    # Unclean leader election (disabled for data consistency)
    unclean.leader.election.enable = false
    
    # Allow everyone if no ACL is found (disabled for security)
    allow.everyone.if.no.acl.found = false
  EOT

  # ============================================================================
  # AUTHENTICATION CONFIGURATION
  # ============================================================================

  # Determine if any authentication method is enabled
  authentication_enabled = (
    var.client_authentication_sasl_iam_enabled ||
    var.client_authentication_sasl_scram_enabled ||
    length(var.client_authentication_tls_certificate_authority_arns) > 0 ||
    var.client_authentication_unauthenticated_enabled
  )

  # ============================================================================
  # ENCRYPTION VALIDATION
  # ============================================================================

  # Validate encryption settings for banking compliance
  encryption_compliant = (
    var.encryption_in_transit_client_broker == "TLS" &&
    var.encryption_in_transit_in_cluster == true
  )

  # Warning message if encryption is not compliant
  encryption_warning = local.encryption_compliant ? "" : "WARNING: Encryption settings do not meet banking compliance requirements. TLS encryption is mandatory."

  # ============================================================================
  # LOGGING CONFIGURATION
  # ============================================================================

  # Determine if any logging is enabled
  logging_enabled = (
    var.cloudwatch_logs_enabled ||
    var.s3_logs_enabled ||
    var.firehose_delivery_stream_name != null
  )

  # ============================================================================
  # MONITORING CONFIGURATION
  # ============================================================================

  # Prometheus exporters configuration
  prometheus_exporters_enabled = var.jmx_exporter_enabled || var.node_exporter_enabled

  # ============================================================================
  # SUBNET VALIDATION
  # ============================================================================

  # Validate that number of broker nodes is a multiple of subnet count
  subnet_count = length(var.subnet_ids)
  broker_nodes_per_az = var.number_of_broker_nodes / local.subnet_count
  subnet_distribution_valid = var.number_of_broker_nodes % local.subnet_count == 0

  # ============================================================================
  # MODULE METADATA
  # ============================================================================

  module_metadata = {
    module_name    = "amazon-msk"
    module_version = "1.0.0"
    cloud_provider = "AWS"
    service        = "Amazon MSK"
    tier           = "Module"
    created_by     = "Terraform_Engineer_Agent"
    adlc_phase     = "Code_Generation_And_Synthesis"
  }

  # ============================================================================
  # SECURITY VALIDATION FLAGS
  # ============================================================================

  security_validations = {
    encryption_at_rest_enabled     = var.encryption_at_rest_kms_key_arn != null
    encryption_in_transit_enabled  = var.encryption_in_transit_client_broker == "TLS"
    encryption_in_cluster_enabled  = var.encryption_in_transit_in_cluster
    iam_authentication_enabled     = var.client_authentication_sasl_iam_enabled
    public_access_disabled         = !var.public_access_enabled
    cloudwatch_logging_enabled     = var.cloudwatch_logs_enabled
    enhanced_monitoring_enabled    = var.enhanced_monitoring != "DEFAULT"
    auto_topic_creation_disabled   = !var.auto_create_topics_enable
    unauthenticated_access_disabled = !var.client_authentication_unauthenticated_enabled
  }

  # Count of security controls enabled
  security_controls_enabled = length([for k, v in local.security_validations : k if v])
  total_security_controls   = length(local.security_validations)

  # Security compliance percentage
  security_compliance_percentage = (local.security_controls_enabled / local.total_security_controls) * 100

  # ============================================================================
  # COST ESTIMATION METADATA
  # ============================================================================

  cost_estimation = {
    broker_instance_type   = var.broker_instance_type
    number_of_brokers      = var.number_of_broker_nodes
    ebs_volume_size_gb     = var.ebs_volume_size
    total_storage_gb       = var.ebs_volume_size * var.number_of_broker_nodes
    storage_mode           = var.storage_mode
    enhanced_monitoring    = var.enhanced_monitoring
    data_transfer_expected = "Variable based on workload"
  }
}
