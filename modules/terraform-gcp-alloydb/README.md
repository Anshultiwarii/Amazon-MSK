# GCP AlloyDB Terraform Module

**Version:** 1.0.0  
**Cloud Provider:** Google Cloud Platform (GCP)  
**Cloud Service:** Google AlloyDB for PostgreSQL  
**Terraform Provider:** hashicorp/google >= 5.0.0, < 6.0.0

## Overview

This Terraform module provides a secure, compliant, and production-ready deployment of **Google AlloyDB for PostgreSQL** on GCP. It is designed for banking and financial services environments with strict security, compliance, and high-availability requirements.

### Key Features

- ✅ **Multi-Environment Support**: Dev, Staging, Production configurations
- ✅ **High Availability**: HIGHLY_AVAILABLE cluster type with REGIONAL instances
- ✅ **Security First**: Private networking, TLS encryption, IAM authentication, audit logging
- ✅ **Compliance Ready**: PCI-DSS, SOC 2, GDPR, RBI, ISO 27001
- ✅ **Automated Backups**: Continuous backups with point-in-time recovery (PITR)
- ✅ **Read Scaling**: Optional read pool for read-heavy workloads
- ✅ **Monitoring & Alerting**: Built-in Cloud Monitoring alerts for production
- ✅ **Encryption**: Google-managed or customer-managed encryption keys (CMEK)
- ✅ **Query Insights**: Performance monitoring and troubleshooting
- ✅ **Deletion Protection**: Prevents accidental deletion of production databases

## Architecture

This module follows the **3-tier Terraform hierarchy**:

1. **Module Tier** (this module): Reusable AlloyDB cluster and instance building block
2. **Product Tier**: Complete database solution (AlloyDB + VPC + Monitoring + Secrets)
3. **Foundation Tier**: Environment-level database orchestration

### Components

- **AlloyDB Cluster**: Highly available PostgreSQL-compatible cluster
- **Primary Instance**: Read-write instance with configurable machine type
- **Read Pool** (optional): Read-only instances for read scaling
- **Continuous Backup**: Automated backups with configurable retention
- **Cloud Monitoring**: CPU, memory, and disk utilization alerts
- **Private Service Connect**: Private connectivity within VPC

## Prerequisites

### Required GCP Resources

1. **VPC Network**: Existing VPC network (self-link format)
2. **Subnet**: Subnet for IP allocation
3. **Private Service Connect**: IP allocation and service connection
4. **IAM Service Account**: Service account for AlloyDB access
5. **GCP Project**: Active GCP project with billing enabled

### Optional GCP Resources

- **KMS Crypto Key**: For customer-managed encryption (CMEK)
- **Secret Manager**: For secure password storage
- **Monitoring Notification Channels**: For alert notifications

### Required Permissions

The Terraform service account needs the following IAM roles:

- `roles/alloydb.admin` - AlloyDB administration
- `roles/compute.networkAdmin` - Network configuration
- `roles/iam.serviceAccountUser` - Service account usage
- `roles/monitoring.alertPolicyEditor` - Alert policy management (for production)
- `roles/cloudkms.cryptoKeyEncrypterDecrypter` - KMS key usage (if using CMEK)

## Usage

### Basic Example (Development)

```hcl
module "alloydb_dev" {
  source = "./modules/terraform-gcp-alloydb"

  # Required inputs
  project_id            = "my-gcp-project-dev"
  region                = "asia-south1"
  network_id            = "projects/my-gcp-project-dev/global/networks/vpc-dev"
  cluster_id            = "alloydb-dev-cluster"
  primary_instance_id   = "alloydb-dev-primary"

  # Optional inputs
  environment           = "dev"
  cluster_type          = "PRIMARY"  # Single-zone for dev
  database_version      = "POSTGRES_14"
  
  # Instance configuration
  primary_instance_machine_type      = "db-standard-2"
  primary_instance_availability_type = "ZONAL"  # Single-zone for dev
  
  # Backup configuration
  enable_continuous_backup = true
  backup_retention_days    = 7  # Shorter retention for dev
  
  # Security
  enable_public_ip     = false
  ssl_mode             = "ENCRYPTED_ONLY"
  deletion_protection  = false  # Allow deletion in dev
  
  # Labels
  labels = {
    environment = "dev"
    team        = "platform"
    cost_center = "engineering"
  }
}
```

### Production Example (High Availability + Read Pool)

```hcl
module "alloydb_prod" {
  source = "./modules/terraform-gcp-alloydb"

  # Required inputs
  project_id            = "my-gcp-project-prod"
  region                = "asia-south1"
  network_id            = "projects/my-gcp-project-prod/global/networks/vpc-prod"
  cluster_id            = "alloydb-prod-cluster"
  primary_instance_id   = "alloydb-prod-primary"

  # Environment
  environment           = "prod"
  
  # High availability configuration
  cluster_type          = "HIGHLY_AVAILABLE"
  database_version      = "POSTGRES_14"
  
  # Instance configuration
  primary_instance_machine_type      = "db-standard-4"
  primary_instance_availability_type = "REGIONAL"  # Multi-zone HA
  
  # Read pool for read scaling
  enable_read_pool      = true
  read_pool_node_count  = 2
  read_pool_machine_type = "db-standard-4"
  
  # Backup configuration
  enable_continuous_backup = true
  backup_retention_days    = 35  # Maximum retention for prod
  backup_window_start_time = "02:00"  # 2 AM UTC
  
  # Security
  enable_public_ip     = false  # REQUIRED for production
  ssl_mode             = "ENCRYPTED_ONLY"  # REQUIRED for production
  deletion_protection  = true  # REQUIRED for production
  
  # Customer-managed encryption (CMEK)
  encryption_config = {
    kms_key_name = "projects/my-gcp-project-prod/locations/asia-south1/keyRings/alloydb-keyring/cryptoKeys/alloydb-key"
  }
  
  # Monitoring
  enable_query_insights = true
  
  # Database flags for security
  database_flags = {
    "cloudsql.iam_authentication" = "on"
    "log_connections"             = "on"
    "log_disconnections"          = "on"
    "log_duration"                = "on"
    "log_statement"               = "all"  # Log all statements for audit
    "log_min_duration_statement" = "1000"  # Log slow queries (>1s)
  }
  
  # Labels for compliance
  labels = {
    environment = "prod"
    team        = "platform"
    cost_center = "operations"
    compliance  = "pci-dss"
    data_classification = "confidential"
  }
}
```

### Example with Initial User and Secret Manager

```hcl
# Generate secure password
resource "random_password" "db_password" {
  length  = 32
  special = true
}

# Store password in Secret Manager
resource "google_secret_manager_secret" "db_password" {
  secret_id = "alloydb-prod-password"
  project   = "my-gcp-project-prod"
  
  replication {
    automatic = true
  }
}

resource "google_secret_manager_secret_version" "db_password" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = random_password.db_password.result
}

# AlloyDB module
module "alloydb_prod" {
  source = "./modules/terraform-gcp-alloydb"

  project_id            = "my-gcp-project-prod"
  region                = "asia-south1"
  network_id            = "projects/my-gcp-project-prod/global/networks/vpc-prod"
  cluster_id            = "alloydb-prod-cluster"
  primary_instance_id   = "alloydb-prod-primary"
  environment           = "prod"
  
  # Initial user with password from Secret Manager
  initial_user = {
    user     = "postgres"
    password = random_password.db_password.result
  }
  
  # ... other configuration ...
}

# Output connection information (sensitive)
output "connection_string" {
  value     = module.alloydb_prod.connection_string
  sensitive = true
}
```

## Inputs

### Required Inputs

| Name | Type | Description |
|------|------|-------------|
| `project_id` | `string` | GCP project ID where AlloyDB will be deployed |
| `region` | `string` | GCP region (must be one of: asia-south1, us-central1, europe-west1) |
| `network_id` | `string` | VPC network ID (self-link format: projects/PROJECT_ID/global/networks/NETWORK_NAME) |
| `cluster_id` | `string` | Unique identifier for the AlloyDB cluster (4-63 chars, lowercase, hyphens) |
| `primary_instance_id` | `string` | Unique identifier for the primary instance (4-63 chars, lowercase, hyphens) |

### Optional Inputs

| Name | Type | Default | Description |
|------|------|---------|-------------|
| `environment` | `string` | `"dev"` | Environment name (dev, staging, prod) |
| `cluster_type` | `string` | `"HIGHLY_AVAILABLE"` | Cluster type (HIGHLY_AVAILABLE or PRIMARY) |
| `database_version` | `string` | `"POSTGRES_14"` | PostgreSQL version (POSTGRES_14 or POSTGRES_15) |
| `primary_instance_machine_type` | `string` | `"db-standard-2"` | Machine type for primary instance |
| `primary_instance_availability_type` | `string` | `"REGIONAL"` | Availability type (REGIONAL or ZONAL) |
| `enable_continuous_backup` | `bool` | `true` | Enable continuous backups for PITR |
| `backup_retention_days` | `number` | `14` | Backup retention (1-35 days) |
| `backup_window_start_time` | `string` | `"20:30"` | Backup window start time (HH:MM UTC) |
| `enable_read_pool` | `bool` | `false` | Enable read pool for read scaling |
| `read_pool_node_count` | `number` | `1` | Number of read pool nodes (1-20) |
| `read_pool_machine_type` | `string` | `"db-standard-2"` | Machine type for read pool instances |
| `enable_public_ip` | `bool` | `false` | Enable public IP (MUST be false for production) |
| `ssl_mode` | `string` | `"ENCRYPTED_ONLY"` | SSL/TLS mode (ENCRYPTED_ONLY recommended) |
| `encryption_config` | `object` | `null` | CMEK configuration (KMS key name) |
| `enable_query_insights` | `bool` | `true` | Enable query insights for monitoring |
| `database_flags` | `map(string)` | See below | PostgreSQL database flags |
| `labels` | `map(string)` | `{}` | Labels for organization and billing |
| `deletion_protection` | `bool` | `true` | Enable deletion protection |
| `initial_user` | `object` | `null` | Initial database user configuration |

**Default Database Flags:**
```hcl
{
  "cloudsql.iam_authentication" = "on"
  "log_connections"             = "on"
  "log_disconnections"          = "on"
  "log_duration"                = "on"
}
```

## Outputs

### Non-Sensitive Outputs

| Name | Type | Description |
|------|------|-------------|
| `cluster_id` | `string` | The ID of the AlloyDB cluster |
| `cluster_name` | `string` | The name of the AlloyDB cluster |
| `cluster_state` | `string` | Current state of the cluster |
| `primary_instance_id` | `string` | The ID of the primary instance |
| `primary_instance_name` | `string` | The name of the primary instance |
| `primary_instance_ip_address` | `string` | Private IP address of the primary instance |
| `read_pool_instance_ids` | `list(string)` | List of read pool instance IDs |
| `database_version` | `string` | PostgreSQL version |
| `region` | `string` | GCP region |
| `project_id` | `string` | GCP project ID |
| `environment` | `string` | Environment name |

### Sensitive Outputs

| Name | Type | Description |
|------|------|-------------|
| `connection_string` | `string` | PostgreSQL connection string |
| `primary_instance_connection_name` | `string` | Connection name for AlloyDB Auth Proxy |
| `initial_user_password` | `string` | Initial user password (if generated) |

## Security & Compliance

### Security Features

- **Encryption at Rest**: Google-managed encryption by default, CMEK optional
- **Encryption in Transit**: TLS 1.2+ enforced via `ssl_mode = ENCRYPTED_ONLY`
- **Private Networking**: No public IP, Private Service Connect only
- **IAM Authentication**: Cloud IAM authentication enabled by default
- **Audit Logging**: Connection and query logging enabled
- **Deletion Protection**: Prevents accidental deletion
- **Query Insights**: Performance monitoring and troubleshooting

### Compliance Frameworks

This module is designed to meet the requirements of:

- **PCI-DSS v3.2.1**: Payment card industry data security
- **SOC 2 Type II**: Service organization controls
- **GDPR**: General data protection regulation
- **RBI Guidelines**: Reserve Bank of India guidelines
- **ISO 27001**: Information security management

### Validation Rules

The module enforces the following validation rules:

1. **Environment**: Must be one of `dev`, `staging`, `prod`
2. **Region**: Must be in approved list (asia-south1, us-central1, europe-west1)
3. **Naming**: Cluster and instance IDs must follow GCP naming conventions
4. **Public IP**: Must be `false` for production environments
5. **SSL Mode**: Must be `ENCRYPTED_ONLY` for production
6. **Backup Retention**: Must be between 1 and 35 days
7. **High Availability**: Must be `HIGHLY_AVAILABLE` for production
8. **Continuous Backup**: Must be enabled for production
9. **Deletion Protection**: Must be enabled for production

## Monitoring & Alerting

### Built-in Alerts (Production Only)

The module automatically creates Cloud Monitoring alert policies for production environments:

1. **High CPU Utilization**: Alert when CPU > 80% for 5 minutes
2. **High Memory Utilization**: Alert when memory > 85% for 5 minutes
3. **High Disk Utilization**: Alert when disk > 80% for 5 minutes

### Metrics Available

- CPU utilization
- Memory utilization
- Disk utilization
- Connection count
- Query performance (via Query Insights)
- Replication lag (for read pools)
- Backup status

## Backup & Recovery

### Continuous Backup

- **Point-in-Time Recovery (PITR)**: Restore to any point within retention window
- **Retention**: Configurable 1-35 days
- **Encryption**: Same encryption as cluster (Google-managed or CMEK)
- **Automated**: Daily backups with configurable window

### Recovery Process

1. Identify recovery point (timestamp)
2. Create new cluster from backup
3. Restore to specific point in time
4. Validate data integrity
5. Update application connection strings

## High Availability

### HIGHLY_AVAILABLE Cluster

- **Multi-Zone**: Instances distributed across zones
- **Automatic Failover**: Transparent failover to standby
- **REGIONAL Instances**: Zone-redundant instances
- **99.99% SLA**: Google's high availability SLA

### Read Pool

- **Read Scaling**: Distribute read traffic across nodes
- **Load Balancing**: Automatic load balancing
- **Consistency**: Read-after-write consistency
- **Scaling**: 1-20 nodes per read pool

## Networking

### Private Service Connect

AlloyDB uses Private Service Connect for secure, private connectivity:

- **Private IP Only**: No public internet exposure
- **VPC Native**: Integrated with VPC network
- **No VPN/Interconnect Required**: Direct private connectivity
- **Low Latency**: Optimized network path

### Connection Methods

1. **Direct Connection**: Using private IP address
2. **AlloyDB Auth Proxy**: Secure proxy with IAM authentication
3. **Private Service Connect**: VPC-native connectivity

## Migration Guide

### From Cloud SQL to AlloyDB

1. **Assessment**: Evaluate workload compatibility
2. **Schema Export**: Export schema using `pg_dump`
3. **Data Export**: Export data using `pg_dump` or Database Migration Service
4. **AlloyDB Deployment**: Deploy AlloyDB using this module
5. **Data Import**: Import data using `pg_restore`
6. **Validation**: Validate data integrity and performance
7. **Cutover**: Update application connection strings

### From On-Premises PostgreSQL

1. **Network Setup**: Configure VPN or Cloud Interconnect
2. **Database Migration Service**: Use DMS for continuous replication
3. **AlloyDB Deployment**: Deploy AlloyDB using this module
4. **Initial Sync**: Perform initial data sync
5. **Continuous Replication**: Enable continuous replication
6. **Validation**: Validate replication lag and data consistency
7. **Cutover**: Switch applications to AlloyDB

## Troubleshooting

### Common Issues

#### 1. Connection Timeout

**Symptom**: Cannot connect to AlloyDB instance  
**Cause**: Network configuration or firewall rules  
**Solution**:
- Verify VPC network configuration
- Check Private Service Connect setup
- Verify IAM permissions
- Check firewall rules

#### 2. High CPU Utilization

**Symptom**: CPU utilization > 80%  
**Cause**: Inefficient queries or insufficient resources  
**Solution**:
- Use Query Insights to identify slow queries
- Optimize queries and indexes
- Consider scaling to larger machine type
- Enable read pool for read-heavy workloads

#### 3. Backup Failures

**Symptom**: Backup failures or missing backups  
**Cause**: Insufficient permissions or storage issues  
**Solution**:
- Verify IAM permissions for backup service account
- Check backup retention settings
- Verify KMS key permissions (if using CMEK)

## Best Practices

### Security

1. **Never Enable Public IP**: Always use private networking
2. **Use IAM Authentication**: Prefer IAM over password authentication
3. **Enable CMEK**: Use customer-managed encryption keys for production
4. **Rotate Passwords**: Rotate passwords every 90 days
5. **Use Secret Manager**: Store passwords in Secret Manager, not Terraform state
6. **Enable Audit Logging**: Enable comprehensive audit logging
7. **Least Privilege**: Grant minimum required IAM permissions

### High Availability

1. **Use HIGHLY_AVAILABLE**: Always use HA clusters for production
2. **Use REGIONAL Instances**: Deploy instances across zones
3. **Enable Read Pool**: Use read pools for read-heavy workloads
4. **Test Failover**: Regularly test failover procedures
5. **Monitor Replication Lag**: Monitor read pool replication lag

### Performance

1. **Right-Size Instances**: Choose appropriate machine types
2. **Use Query Insights**: Monitor and optimize query performance
3. **Optimize Indexes**: Create appropriate indexes
4. **Use Connection Pooling**: Implement connection pooling in applications
5. **Monitor Metrics**: Regularly review Cloud Monitoring metrics

### Cost Optimization

1. **Dev/Staging**: Use smaller machine types and single-zone for non-prod
2. **Backup Retention**: Use shorter retention for dev environments
3. **Read Pool**: Only enable read pool when needed
4. **Monitoring**: Review and optimize monitoring costs
5. **Labels**: Use labels for cost allocation and tracking

## Versioning

This module follows [Semantic Versioning](https://semver.org/):

- **MAJOR**: Breaking changes (e.g., removed variables, incompatible changes)
- **MINOR**: New features (backward-compatible)
- **PATCH**: Bug fixes (backward-compatible)

**Current Version**: 1.0.0 (Initial Release)

## Support

### Documentation

- [Google AlloyDB Documentation](https://cloud.google.com/alloydb/docs)
- [Terraform Google Provider](https://registry.terraform.io/providers/hashicorp/google/latest/docs)
- [AlloyDB Best Practices](https://cloud.google.com/alloydb/docs/best-practices)

### Getting Help

1. Review this README and module documentation
2. Check Terraform plan output for validation errors
3. Review Cloud Logging for AlloyDB logs
4. Contact your platform team or cloud architect

## License

This module is proprietary and intended for internal use only.

## Authors

- **Generated By**: Terraform_Engineer_Agent
- **Module Version**: 1.0.0
- **Generated At**: 2025-01-10

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and changes.
