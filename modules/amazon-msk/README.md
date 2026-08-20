# Amazon MSK Terraform Module

## Overview

This Terraform module provisions a production-ready **Amazon MSK (Managed Streaming for Apache Kafka)** cluster on AWS with enterprise-grade security, monitoring, and compliance controls suitable for banking and financial services environments.

## Module Information

- **Module Name**: `amazon-msk`
- **Version**: `1.0.0`
- **Cloud Provider**: AWS
- **Terraform Provider**: `hashicorp/aws >= 5.0.0, < 6.0.0`
- **Terraform Version**: `>= 1.5.0`
- **Service**: Amazon MSK (Managed Streaming for Apache Kafka)
- **Tier**: Module (Reusable Infrastructure Building Block)

## Features

### Security & Compliance

- ✅ **Encryption at Rest**: KMS-based encryption for all data stored on EBS volumes
- ✅ **Encryption in Transit**: TLS encryption for client-broker and inter-broker communication
- ✅ **IAM Authentication**: SASL/IAM authentication for secure cluster access
- ✅ **SASL/SCRAM Authentication**: Username/password authentication with AWS Secrets Manager
- ✅ **TLS Certificate Authentication**: Mutual TLS (mTLS) using ACM Private CA
- ✅ **Private Networking**: VPC-based deployment with no public access (configurable)
- ✅ **Security Groups**: Network-level access control for broker nodes
- ✅ **Compliance Tagging**: Mandatory tags for Environment, CostCenter, Owner, Compliance Framework

### Monitoring & Observability

- ✅ **CloudWatch Logs**: Broker logs exported to CloudWatch for centralized logging
- ✅ **Enhanced Monitoring**: Per-broker, per-topic, or per-partition metrics
- ✅ **Prometheus Exporters**: JMX and Node exporters for Prometheus integration
- ✅ **S3 Logging**: Optional S3 export for long-term log retention
- ✅ **Kinesis Firehose**: Optional streaming log delivery to data lakes

### High Availability & Scalability

- ✅ **Multi-AZ Deployment**: Broker nodes distributed across 2-3 availability zones
- ✅ **Configurable Replication**: Default replication factor of 3 for data durability
- ✅ **Auto-Scaling Storage**: EBS volumes from 100 GB to 16 TB per broker
- ✅ **Tiered Storage**: Optional tiered storage for cost-effective long-term retention
- ✅ **Instance Flexibility**: Support for kafka.m5, kafka.m7g, and kafka.t3 instance families

### Kafka Configuration

- ✅ **Custom Server Properties**: Banking-compliant Kafka defaults (auto-create disabled, etc.)
- ✅ **Version Support**: Apache Kafka 2.8.x, 3.x, and later versions
- ✅ **Configuration Management**: MSK Configuration for custom Kafka settings
- ✅ **Topic Management**: Controlled topic creation with replication and partition defaults

## Usage

### Basic Example

```hcl
module "msk_cluster" {
  source = "./modules/amazon-msk"

  # Cluster Configuration
  cluster_name           = "banking-events-cluster"
  kafka_version          = "3.5.1"
  number_of_broker_nodes = 3
  broker_instance_type   = "kafka.m5.large"

  # Networking
  vpc_id             = "vpc-0123456789abcdef0"
  subnet_ids         = ["subnet-abc123", "subnet-def456", "subnet-ghi789"]
  security_group_ids = ["sg-0123456789abcdef0"]

  # Storage
  ebs_volume_size = 1000 # 1 TB per broker
  storage_mode    = "LOCAL"

  # Encryption (MANDATORY for banking)
  encryption_at_rest_kms_key_arn      = "arn:aws:kms:us-east-1:123456789012:key/12345678-1234-1234-1234-123456789012"
  encryption_in_transit_client_broker = "TLS"
  encryption_in_transit_in_cluster    = true

  # Authentication
  client_authentication_sasl_iam_enabled = true
  client_authentication_sasl_scram_enabled = false
  client_authentication_unauthenticated_enabled = false

  # Logging (MANDATORY for banking)
  cloudwatch_logs_enabled = true
  s3_logs_enabled         = false

  # Monitoring
  enhanced_monitoring   = "PER_BROKER"
  jmx_exporter_enabled  = true
  node_exporter_enabled = true

  # Mandatory Banking Tags
  environment          = "production"
  cost_center          = "CC1234"
  owner                = "platform-team"
  compliance_framework = "PCI-DSS"

  tags = {
    Project     = "Banking-Event-Streaming"
    Application = "Transaction-Processing"
  }
}
```

### Advanced Example with Custom Configuration

```hcl
module "msk_cluster_advanced" {
  source = "./modules/amazon-msk"

  # Cluster Configuration
  cluster_name           = "banking-analytics-cluster"
  kafka_version          = "3.5.1"
  number_of_broker_nodes = 6
  broker_instance_type   = "kafka.m5.2xlarge"

  # Networking
  vpc_id             = "vpc-0123456789abcdef0"
  subnet_ids         = ["subnet-abc123", "subnet-def456", "subnet-ghi789"]
  security_group_ids = ["sg-0123456789abcdef0"]
  public_access_enabled = false

  # Storage
  ebs_volume_size = 5000 # 5 TB per broker
  storage_mode    = "TIERED" # Cost-effective long-term storage

  # Encryption
  encryption_at_rest_kms_key_arn      = "arn:aws:kms:us-east-1:123456789012:key/12345678-1234-1234-1234-123456789012"
  encryption_in_transit_client_broker = "TLS"
  encryption_in_transit_in_cluster    = true

  # Authentication (Multi-method)
  client_authentication_sasl_iam_enabled   = true
  client_authentication_sasl_scram_enabled = true
  client_authentication_tls_certificate_authority_arns = [
    "arn:aws:acm-pca:us-east-1:123456789012:certificate-authority/12345678-1234-1234-1234-123456789012"
  ]

  # Logging (Multi-destination)
  cloudwatch_logs_enabled        = true
  s3_logs_enabled                = true
  s3_logs_bucket                 = "banking-msk-logs-bucket"
  s3_logs_prefix                 = "msk-logs/analytics-cluster/"
  firehose_delivery_stream_name  = "msk-logs-firehose-stream"

  # Monitoring
  enhanced_monitoring   = "PER_TOPIC_PER_BROKER"
  jmx_exporter_enabled  = true
  node_exporter_enabled = true

  # Custom Kafka Configuration
  configuration_name = "banking-analytics-config"
  auto_create_topics_enable = false
  default_replication_factor = 3
  min_insync_replicas = 2
  num_partitions = 6

  # Mandatory Banking Tags
  environment          = "production"
  cost_center          = "CC5678"
  owner                = "data-platform-team"
  compliance_framework = "SOC2"

  tags = {
    Project     = "Banking-Analytics"
    Application = "Real-Time-Analytics"
    DataClass   = "Confidential"
  }
}
```

## Requirements

### Prerequisites

1. **AWS Account** with appropriate IAM permissions
2. **VPC** with at least 2-3 private subnets across different availability zones
3. **Security Groups** configured to allow Kafka traffic (ports 9092, 9094, 9096, 2181)
4. **KMS Key** for encryption at rest (mandatory for banking)
5. **CloudWatch Log Group** (auto-created if not provided)

### IAM Permissions

The Terraform execution role requires the following AWS permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "kafka:CreateCluster",
        "kafka:DeleteCluster",
        "kafka:DescribeCluster",
        "kafka:UpdateCluster",
        "kafka:UpdateClusterConfiguration",
        "kafka:UpdateMonitoring",
        "kafka:UpdateSecurity",
        "kafka:TagResource",
        "kafka:UntagResource",
        "kafka:ListClusters",
        "kafka:CreateConfiguration",
        "kafka:DescribeConfiguration",
        "kafka:UpdateConfiguration",
        "ec2:DescribeSubnets",
        "ec2:DescribeVpcs",
        "ec2:DescribeSecurityGroups",
        "kms:DescribeKey",
        "kms:CreateGrant",
        "logs:CreateLogGroup",
        "logs:DescribeLogGroups",
        "logs:PutRetentionPolicy",
        "logs:TagLogGroup"
      ],
      "Resource": "*"
    }
  ]
}
```

## Inputs

### Required Inputs

| Name | Description | Type | Validation |
|------|-------------|------|------------|
| `cluster_name` | Name of the MSK cluster | `string` | 1-64 alphanumeric characters and hyphens |
| `kafka_version` | Apache Kafka version | `string` | Semantic version format (e.g., 3.5.1) |
| `number_of_broker_nodes` | Number of broker nodes | `number` | 3-30, must be multiple of subnet count |
| `broker_instance_type` | EC2 instance type for brokers | `string` | kafka.m5.*, kafka.m7g.*, kafka.t3.* |
| `subnet_ids` | List of subnet IDs | `list(string)` | 2-3 subnets across different AZs |
| `security_group_ids` | List of security group IDs | `list(string)` | 1-5 security groups |
| `vpc_id` | VPC ID | `string` | Valid AWS VPC ID format |
| `environment` | Environment name | `string` | dev, staging, production, uat, qa |
| `cost_center` | Cost center identifier | `string` | 4-10 uppercase alphanumeric |
| `owner` | Owner/team responsible | `string` | 3-50 characters |

### Optional Inputs (Security)

| Name | Description | Type | Default |
|------|-------------|------|---------||
| `encryption_at_rest_kms_key_arn` | KMS key ARN for encryption at rest | `string` | `null` (uses AWS managed key) |
| `encryption_in_transit_client_broker` | Client-broker encryption | `string` | `"TLS"` |
| `encryption_in_transit_in_cluster` | Inter-broker encryption | `bool` | `true` |
| `client_authentication_sasl_iam_enabled` | Enable IAM authentication | `bool` | `true` |
| `client_authentication_sasl_scram_enabled` | Enable SCRAM authentication | `bool` | `false` |
| `client_authentication_tls_certificate_authority_arns` | ACM CA ARNs for mTLS | `list(string)` | `[]` |
| `client_authentication_unauthenticated_enabled` | Allow unauthenticated access | `bool` | `false` |
| `public_access_enabled` | Enable public access | `bool` | `false` |

### Optional Inputs (Storage)

| Name | Description | Type | Default |
|------|-------------|------|---------||
| `ebs_volume_size` | EBS volume size in GB | `number` | `1000` |
| `storage_mode` | Storage mode (LOCAL or TIERED) | `string` | `"LOCAL"` |

### Optional Inputs (Monitoring & Logging)

| Name | Description | Type | Default |
|------|-------------|------|---------||
| `cloudwatch_logs_enabled` | Enable CloudWatch Logs | `bool` | `true` |
| `cloudwatch_log_group_name` | CloudWatch Log Group name | `string` | Auto-generated |
| `s3_logs_enabled` | Enable S3 logging | `bool` | `false` |
| `s3_logs_bucket` | S3 bucket for logs | `string` | `null` |
| `s3_logs_prefix` | S3 key prefix | `string` | `"msk-logs/"` |
| `firehose_delivery_stream_name` | Firehose stream name | `string` | `null` |
| `enhanced_monitoring` | Enhanced monitoring level | `string` | `"PER_BROKER"` |
| `jmx_exporter_enabled` | Enable JMX Exporter | `bool` | `true` |
| `node_exporter_enabled` | Enable Node Exporter | `bool` | `true` |

### Optional Inputs (Kafka Configuration)

| Name | Description | Type | Default |
|------|-------------|------|---------||
| `configuration_name` | Custom MSK configuration name | `string` | `null` |
| `configuration_revision` | Configuration revision | `number` | Latest |
| `auto_create_topics_enable` | Enable auto topic creation | `bool` | `false` |
| `default_replication_factor` | Default replication factor | `number` | `3` |
| `min_insync_replicas` | Min in-sync replicas | `number` | `2` |
| `num_partitions` | Default partition count | `number` | `3` |

## Outputs

### Cluster Identification

| Name | Description | Sensitive |
|------|-------------|-----------||
| `cluster_arn` | MSK cluster ARN | No |
| `cluster_name` | MSK cluster name | No |
| `cluster_id` | MSK cluster ID | No |
| `current_version` | Current cluster version | No |
| `kafka_version` | Kafka version | No |

### Connection Endpoints

| Name | Description | Sensitive |
|------|-------------|-----------||
| `bootstrap_brokers_tls` | TLS bootstrap brokers (RECOMMENDED) | No |
| `bootstrap_brokers_sasl_iam` | SASL/IAM bootstrap brokers (RECOMMENDED) | No |
| `bootstrap_brokers_sasl_scram` | SASL/SCRAM bootstrap brokers | No |
| `bootstrap_brokers` | Plaintext bootstrap brokers | No |
| `zookeeper_connect_string` | ZooKeeper connection string | No |
| `zookeeper_connect_string_tls` | ZooKeeper TLS connection string | No |

### Security & Compliance

| Name | Description |
|------|-------------|
| `encryption_at_rest_kms_key_arn` | KMS key ARN |
| `encryption_in_transit_client_broker` | Client-broker encryption setting |
| `encryption_in_transit_in_cluster` | Inter-broker encryption enabled |
| `iam_authentication_enabled` | IAM auth enabled |
| `scram_authentication_enabled` | SCRAM auth enabled |
| `tls_authentication_enabled` | TLS auth enabled |

### Monitoring

| Name | Description |
|------|-------------|
| `cloudwatch_log_group_name` | CloudWatch Log Group name |
| `cloudwatch_log_group_arn` | CloudWatch Log Group ARN |
| `enhanced_monitoring_level` | Enhanced monitoring level |

## Security Best Practices

### Banking & Financial Services Compliance

1. **Encryption**
   - ✅ Always use KMS customer-managed keys (CMK) for encryption at rest
   - ✅ Enforce TLS for all client-broker communication
   - ✅ Enable inter-broker encryption
   - ❌ Never use PLAINTEXT encryption mode in production

2. **Authentication**
   - ✅ Use IAM authentication for AWS-native integration
   - ✅ Use SASL/SCRAM with AWS Secrets Manager for username/password auth
   - ✅ Use mTLS for certificate-based authentication
   - ❌ Never enable unauthenticated access in production

3. **Networking**
   - ✅ Deploy MSK in private subnets only
   - ✅ Use security groups to restrict access to known IP ranges
   - ✅ Disable public access for production environments
   - ✅ Use AWS PrivateLink or VPN for external access

4. **Logging & Monitoring**
   - ✅ Enable CloudWatch Logs for all broker logs
   - ✅ Enable enhanced monitoring (PER_BROKER or higher)
   - ✅ Export logs to S3 for long-term retention (7+ years for banking)
   - ✅ Enable Prometheus exporters for metrics

5. **Tagging & Governance**
   - ✅ Include mandatory tags: Environment, CostCenter, Owner, ComplianceFramework
   - ✅ Use consistent naming conventions
   - ✅ Implement tag-based access control (TBAC)

## Validation Checks

The module includes built-in validation checks:

1. **Encryption Compliance**: Ensures TLS is enabled for client-broker and inter-broker communication
2. **Subnet Distribution**: Validates broker nodes are evenly distributed across availability zones
3. **Authentication**: Ensures at least one authentication method is enabled
4. **Logging**: Validates logging is enabled for audit compliance
5. **Public Access**: Prevents public access in production environments

## Cost Estimation

### Example: 3-broker cluster (kafka.m5.large)

- **Broker Instances**: 3 × kafka.m5.large × $0.21/hour = ~$453/month
- **Storage**: 3 × 1000 GB × $0.10/GB-month = ~$300/month
- **Data Transfer**: Variable (typically $50-200/month)
- **Enhanced Monitoring**: ~$10/month
- **CloudWatch Logs**: ~$5-20/month

**Total**: ~$820-990/month for a basic 3-broker production cluster

### Cost Optimization Tips

- Use tiered storage for long-term data retention (50% cost savings)
- Right-size broker instances based on workload (start with kafka.m5.large)
- Enable compression (producer-side) to reduce storage and transfer costs
- Use VPC endpoints to avoid data transfer charges

## Troubleshooting

### Common Issues

1. **Cluster creation fails with subnet error**
   - Ensure subnets are in different availability zones
   - Verify number_of_broker_nodes is a multiple of subnet count

2. **Cannot connect to cluster**
   - Verify security group allows inbound traffic on Kafka ports (9092, 9094, 9096)
   - Check IAM permissions for SASL/IAM authentication
   - Ensure clients are in the same VPC or connected via VPN/PrivateLink

3. **Encryption validation fails**
   - Verify KMS key exists and Terraform has permissions
   - Ensure encryption_in_transit_client_broker is set to "TLS"
   - Confirm encryption_in_transit_in_cluster is true

4. **CloudWatch logs not appearing**
   - Verify CloudWatch Log Group was created successfully
   - Check IAM permissions for MSK to write to CloudWatch
   - Allow 5-10 minutes for initial log delivery

## Maintenance & Operations

### Version Upgrades

```hcl
# Update kafka_version to upgrade
kafka_version = "3.6.0" # from 3.5.1
```

**Note**: Kafka version upgrades are rolling updates with zero downtime.

### Scaling Broker Nodes

```hcl
# Increase broker count (must be multiple of subnet count)
number_of_broker_nodes = 6 # from 3
```

**Note**: Scaling operations may take 30-60 minutes.

### Storage Expansion

```hcl
# Increase EBS volume size
ebs_volume_size = 2000 # from 1000 GB
```

**Note**: Storage can only be increased, not decreased.

## Module Versioning (SemVer)

- **Current Version**: `1.0.0`
- **Version Type**: Initial Release
- **Breaking Changes**: None
- **Backward Compatibility**: N/A (initial release)

### Version History

| Version | Date | Changes |
|---------|------|---------||
| 1.0.0 | 2025-01-10 | Initial release with full banking compliance features |

## Support & Contribution

### Reporting Issues

For issues, questions, or feature requests:
1. Check existing documentation and troubleshooting guide
2. Review Terraform plan output for validation errors
3. Contact the Platform Engineering team

### Module Governance

- **Owner**: Platform Engineering Team
- **Approval Required**: Yes (for production deployments)
- **Change Management**: Follow ADLC workflow (Architect → Engineer → Test → Deploy)
- **Security Review**: Mandatory for all changes

## License

Internal use only. Proprietary to the organization.

## References

- [AWS MSK Documentation](https://docs.aws.amazon.com/msk/)
- [Apache Kafka Documentation](https://kafka.apache.org/documentation/)
- [Terraform AWS Provider - MSK](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/msk_cluster)
- [AWS MSK Best Practices](https://docs.aws.amazon.com/msk/latest/developerguide/best-practices.html)
- [PCI-DSS Compliance Guide](https://www.pcisecuritystandards.org/)

---

**Module Version**: 1.0.0  
**Last Updated**: 2025-01-10  
**Maintained By**: Terraform_Engineer_Agent (ADLC)
