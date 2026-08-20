# Amazon MSK Terraform Module - Basic Usage Example
# This example demonstrates a minimal production-ready MSK cluster for banking environments

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0.0, < 6.0.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"

  default_tags {
    tags = {
      ManagedBy   = "Terraform"
      Environment = "dev"
      Project     = "MSK-Example"
    }
  }
}

# ============================================================================
# DATA SOURCES (Existing Infrastructure)
# ============================================================================

# VPC where MSK will be deployed
data "aws_vpc" "main" {
  id = "vpc-0123456789abcdef0" # Replace with your VPC ID
}

# Private subnets across multiple AZs
data "aws_subnets" "private" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.main.id]
  }

  filter {
    name   = "tag:Name"
    values = ["*private*"]
  }
}

# KMS key for encryption at rest
data "aws_kms_key" "msk" {
  key_id = "alias/msk-encryption-key" # Replace with your KMS key alias or ID
}

# ============================================================================
# SECURITY GROUP (MSK Broker Access)
# ============================================================================

resource "aws_security_group" "msk_brokers" {
  name_prefix = "msk-brokers-"
  description = "Security group for MSK broker nodes"
  vpc_id      = data.aws_vpc.main.id

  # Kafka plaintext (port 9092) - NOT RECOMMENDED for production
  # ingress {
  #   from_port   = 9092
  #   to_port     = 9092
  #   protocol    = "tcp"
  #   cidr_blocks = [data.aws_vpc.main.cidr_block]
  #   description = "Kafka PLAINTEXT"
  # }

  # Kafka TLS (port 9094) - RECOMMENDED
  ingress {
    from_port   = 9094
    to_port     = 9094
    protocol    = "tcp"
    cidr_blocks = [data.aws_vpc.main.cidr_block]
    description = "Kafka TLS"
  }

  # Kafka SASL/IAM (port 9098)
  ingress {
    from_port   = 9098
    to_port     = 9098
    protocol    = "tcp"
    cidr_blocks = [data.aws_vpc.main.cidr_block]
    description = "Kafka SASL/IAM"
  }

  # Kafka SASL/SCRAM (port 9096)
  ingress {
    from_port   = 9096
    to_port     = 9096
    protocol    = "tcp"
    cidr_blocks = [data.aws_vpc.main.cidr_block]
    description = "Kafka SASL/SCRAM"
  }

  # ZooKeeper plaintext (port 2181)
  ingress {
    from_port   = 2181
    to_port     = 2181
    protocol    = "tcp"
    cidr_blocks = [data.aws_vpc.main.cidr_block]
    description = "ZooKeeper plaintext"
  }

  # ZooKeeper TLS (port 2182)
  ingress {
    from_port   = 2182
    to_port     = 2182
    protocol    = "tcp"
    cidr_blocks = [data.aws_vpc.main.cidr_block]
    description = "ZooKeeper TLS"
  }

  # Prometheus JMX Exporter (port 11001)
  ingress {
    from_port   = 11001
    to_port     = 11001
    protocol    = "tcp"
    cidr_blocks = [data.aws_vpc.main.cidr_block]
    description = "Prometheus JMX Exporter"
  }

  # Prometheus Node Exporter (port 11002)
  ingress {
    from_port   = 11002
    to_port     = 11002
    protocol    = "tcp"
    cidr_blocks = [data.aws_vpc.main.cidr_block]
    description = "Prometheus Node Exporter"
  }

  # Egress - Allow all outbound traffic
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
    description = "Allow all outbound traffic"
  }

  tags = {
    Name = "msk-brokers-sg"
  }

  lifecycle {
    create_before_destroy = true
  }
}

# ============================================================================
# AMAZON MSK CLUSTER (Basic Configuration)
# ============================================================================

module "msk_cluster" {
  source = "../../" # Path to the amazon-msk module

  # --------------------------------------------------------------------------
  # CLUSTER CONFIGURATION
  # --------------------------------------------------------------------------

  cluster_name           = "banking-events-dev"
  kafka_version          = "3.5.1"
  number_of_broker_nodes = 3 # Minimum for production HA
  broker_instance_type   = "kafka.m5.large"

  # --------------------------------------------------------------------------
  # NETWORKING
  # --------------------------------------------------------------------------

  vpc_id             = data.aws_vpc.main.id
  subnet_ids         = slice(data.aws_subnets.private.ids, 0, 3) # First 3 private subnets
  security_group_ids = [aws_security_group.msk_brokers.id]
  public_access_enabled = false # NEVER enable for production banking

  # --------------------------------------------------------------------------
  # STORAGE
  # --------------------------------------------------------------------------

  ebs_volume_size = 1000 # 1 TB per broker (adjust based on retention needs)
  storage_mode    = "LOCAL" # Use "TIERED" for cost-effective long-term storage

  # --------------------------------------------------------------------------
  # ENCRYPTION (MANDATORY FOR BANKING)
  # --------------------------------------------------------------------------

  encryption_at_rest_kms_key_arn      = data.aws_kms_key.msk.arn
  encryption_in_transit_client_broker = "TLS" # MANDATORY: Never use PLAINTEXT
  encryption_in_transit_in_cluster    = true  # MANDATORY: Inter-broker encryption

  # --------------------------------------------------------------------------
  # AUTHENTICATION
  # --------------------------------------------------------------------------

  client_authentication_sasl_iam_enabled        = true  # RECOMMENDED for AWS-native auth
  client_authentication_sasl_scram_enabled      = false # Enable if username/password auth needed
  client_authentication_tls_certificate_authority_arns = [] # Enable for mTLS
  client_authentication_unauthenticated_enabled = false # NEVER enable for production

  # --------------------------------------------------------------------------
  # LOGGING (MANDATORY FOR BANKING COMPLIANCE)
  # --------------------------------------------------------------------------

  cloudwatch_logs_enabled = true
  # cloudwatch_log_group_name is auto-generated: /aws/msk/banking-events-dev

  s3_logs_enabled = false # Enable for long-term log retention (7+ years)
  # s3_logs_bucket  = "banking-msk-logs-bucket"
  # s3_logs_prefix  = "msk-logs/banking-events-dev/"

  firehose_delivery_stream_name = null # Optional: Stream logs to data lake

  # --------------------------------------------------------------------------
  # MONITORING
  # --------------------------------------------------------------------------

  enhanced_monitoring   = "PER_BROKER" # Options: DEFAULT, PER_BROKER, PER_TOPIC_PER_BROKER, PER_TOPIC_PER_PARTITION
  jmx_exporter_enabled  = true         # Enable for Prometheus metrics
  node_exporter_enabled = true         # Enable for system metrics

  # --------------------------------------------------------------------------
  # KAFKA CONFIGURATION (Banking-Compliant Defaults)
  # --------------------------------------------------------------------------

  configuration_name         = "banking-events-config" # Creates custom MSK configuration
  auto_create_topics_enable  = false                   # RECOMMENDED: Disable for production
  default_replication_factor = 3                       # MANDATORY: Minimum 3 for HA
  min_insync_replicas        = 2                       # MANDATORY: Minimum 2 for durability
  num_partitions             = 3                       # Default partitions for auto-created topics

  # --------------------------------------------------------------------------
  # MANDATORY BANKING TAGS
  # --------------------------------------------------------------------------

  environment          = "dev"
  cost_center          = "CC1234"          # Replace with your cost center
  owner                = "platform-team"   # Replace with your team name
  compliance_framework = "PCI-DSS"         # Options: PCI-DSS, SOC2, GDPR, HIPAA, ISO27001

  # --------------------------------------------------------------------------
  # ADDITIONAL TAGS
  # --------------------------------------------------------------------------

  tags = {
    Project     = "Banking-Event-Streaming"
    Application = "Transaction-Processing"
    Tier        = "Data-Platform"
    Criticality = "High"
  }

  # --------------------------------------------------------------------------
  # TIMEOUTS (Optional)
  # --------------------------------------------------------------------------

  timeouts = {
    create = "120m"
    update = "120m"
    delete = "90m"
  }
}

# ============================================================================
# OUTPUTS
# ============================================================================

output "cluster_arn" {
  description = "ARN of the MSK cluster"
  value       = module.msk_cluster.cluster_arn
}

output "bootstrap_brokers_tls" {
  description = "TLS bootstrap brokers (RECOMMENDED for production)"
  value       = module.msk_cluster.bootstrap_brokers_tls
}

output "bootstrap_brokers_sasl_iam" {
  description = "SASL/IAM bootstrap brokers (RECOMMENDED for AWS-native auth)"
  value       = module.msk_cluster.bootstrap_brokers_sasl_iam
}

output "zookeeper_connect_string" {
  description = "ZooKeeper connection string"
  value       = module.msk_cluster.zookeeper_connect_string
}

output "cloudwatch_log_group_name" {
  description = "CloudWatch Log Group for MSK broker logs"
  value       = module.msk_cluster.cloudwatch_log_group_name
}

output "security_group_id" {
  description = "Security group ID for MSK brokers"
  value       = aws_security_group.msk_brokers.id
}

# ============================================================================
# USAGE INSTRUCTIONS
# ============================================================================

# 1. Update the following values:
#    - VPC ID (data.aws_vpc.main.id)
#    - Subnet IDs (data.aws_subnets.private)
#    - KMS key (data.aws_kms_key.msk.key_id)
#    - Cost center, owner, and tags
#
# 2. Initialize Terraform:
#    terraform init
#
# 3. Review the plan:
#    terraform plan
#
# 4. Apply the configuration:
#    terraform apply
#
# 5. Connect to the cluster using bootstrap_brokers_sasl_iam:
#    - Use AWS IAM authentication
#    - Configure Kafka clients with SASL_SSL protocol
#    - Use security mechanism: AWS_MSK_IAM
#
# Example Kafka client configuration:
#
# security.protocol=SASL_SSL
# sasl.mechanism=AWS_MSK_IAM
# sasl.jaas.config=software.amazon.msk.auth.iam.IAMLoginModule required;
# sasl.client.callback.handler.class=software.amazon.msk.auth.iam.IAMClientCallbackHandler
