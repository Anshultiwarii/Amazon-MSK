# Terraform Standards

**Version:** 1.0.0  
**Last Updated:** 2024-01-10  
**Organization:** Platform Engineering Team

## Purpose

This document defines the Terraform coding standards, best practices, and requirements for infrastructure-as-code across AWS, Azure, and GCP cloud platforms.

All Terraform code must comply with these standards to pass the Review_Agent static code analysis gate.

---

## Table of Contents

1. [General Principles](#general-principles)
2. [Naming Conventions](#naming-conventions)
3. [Code Organization](#code-organization)
4. [Variables and Outputs](#variables-and-outputs)
5. [Resource Configuration](#resource-configuration)
6. [Metadata and Tagging](#metadata-and-tagging)
7. [Security Requirements](#security-requirements)
8. [Documentation Requirements](#documentation-requirements)
9. [Module Standards](#module-standards)
10. [Cloud-Specific Standards](#cloud-specific-standards)

---

## General Principles

### 1. Infrastructure as Code Best Practices

- **Declarative Configuration**: Use declarative Terraform syntax; avoid imperative scripting
- **Idempotency**: All Terraform code must be idempotent and safe to run multiple times
- **Version Control**: All Terraform code must be stored in version control (Git)
- **State Management**: Use remote state backends (S3, Azure Storage, GCS) with state locking
- **No Manual Changes**: Never manually modify infrastructure managed by Terraform

### 2. Code Quality

- **Readability**: Code must be readable and self-documenting
- **Simplicity**: Prefer simple, straightforward solutions over complex abstractions
- **Consistency**: Follow consistent patterns across all modules and environments
- **DRY Principle**: Don't Repeat Yourself - use modules for reusable components

### 3. Terraform Version Requirements

- **Minimum Version**: Terraform >= 1.5.0
- **Version Constraints**: Always specify Terraform version constraints in `terraform` block
- **Provider Versions**: Pin provider versions to avoid breaking changes

```hcl
terraform {
  required_version = ">= 1.5.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}
```

---

## Naming Conventions

### 1. Terraform Identifiers

**All Terraform identifiers must use `lowercase_with_underscores`:**

- **Variables**: `environment`, `vpc_id`, `subnet_ids`, `security_group_ids`
- **Resources**: `main_vpc`, `database_subnet_group`, `application_security_group`
- **Outputs**: `vpc_id`, `database_endpoint`, `load_balancer_dns`
- **Locals**: `common_tags`, `resource_prefix`, `availability_zones`
- **Modules**: `networking`, `database_cluster`, `kubernetes_cluster`

**Invalid Examples:**
```hcl
# ❌ WRONG - CamelCase
variable "VpcId" {}
resource "aws_vpc" "MainVPC" {}

# ❌ WRONG - kebab-case
variable "vpc-id" {}
resource "aws_vpc" "main-vpc" {}

# ❌ WRONG - Mixed case
variable "vpcID" {}
resource "aws_vpc" "mainVpc" {}
```

**Valid Examples:**
```hcl
# ✅ CORRECT
variable "vpc_id" {}
resource "aws_vpc" "main_vpc" {}
output "database_endpoint" {}
```

### 2. Cloud Resource Names

Cloud resource names should follow this pattern:

```
{environment}-{application}-{service}-{component}
```

**Requirements:**
- Use lowercase letters, numbers, and hyphens only
- Maximum length: 63 characters (cloud provider limit)
- Must start with a letter
- No consecutive hyphens
- No trailing hyphens

**Examples:**
```hcl
# AWS
name = "prod-banking-api-elasticache"
name = "dev-payments-app-rds"

# Azure
name = "prod-banking-api-redis"
name = "dev-payments-app-postgresql"

# GCP
name = "prod-banking-api-memorystore"
name = "dev-payments-app-cloudsql"
```

---

## Code Organization

### 1. File Structure

Standard Terraform module structure:

```
module/
├── main.tf           # Primary resource definitions
├── variables.tf      # Input variable declarations
├── outputs.tf        # Output value declarations
├── versions.tf       # Terraform and provider version constraints
├── locals.tf         # Local value definitions (optional)
├── data.tf           # Data source definitions (optional)
├── README.md         # Module documentation
└── examples/         # Example usage
    └── basic/
        ├── main.tf
        └── variables.tf
```

### 2. File Organization Rules

- **main.tf**: Contains primary resource definitions
- **variables.tf**: All input variables, alphabetically sorted
- **outputs.tf**: All outputs, alphabetically sorted
- **versions.tf**: Terraform and provider version constraints
- **locals.tf**: Local values and computed values
- **data.tf**: Data source lookups

### 3. Resource Grouping

Group related resources together with comments:

```hcl
#------------------------------------------------------------------------------
# VPC and Networking
#------------------------------------------------------------------------------

resource "aws_vpc" "main" {
  # ...
}

resource "aws_subnet" "private" {
  # ...
}

#------------------------------------------------------------------------------
# Security Groups
#------------------------------------------------------------------------------

resource "aws_security_group" "database" {
  # ...
}
```

---

## Variables and Outputs

### 1. Variable Requirements

Every variable must have:

1. **Description**: Meaningful, complete description
2. **Type**: Explicit type constraint
3. **Default** (optional): Default value where appropriate
4. **Validation** (optional): Validation rules where appropriate

**Example:**

```hcl
variable "environment" {
  description = "Environment name (dev, staging, prod). Used for resource naming and tagging."
  type        = string
  
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC. Must be a valid IPv4 CIDR block."
  type        = string
  default     = "10.0.0.0/16"
  
  validation {
    condition     = can(cidrhost(var.vpc_cidr, 0))
    error_message = "VPC CIDR must be a valid IPv4 CIDR block."
  }
}

variable "enable_encryption" {
  description = "Enable encryption at rest for all applicable resources. Required for production environments."
  type        = bool
  default     = true
}
```

### 2. Invalid Variable Examples

```hcl
# ❌ WRONG - No description
variable "vpc_id" {
  type = string
}

# ❌ WRONG - Meaningless description
variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

# ❌ WRONG - Too short description
variable "vpc_id" {
  description = "ID"
  type        = string
}

# ❌ WRONG - No type
variable "vpc_id" {
  description = "The VPC identifier where resources will be deployed"
}
```

### 3. Output Requirements

Every output must have:

1. **Description**: Meaningful explanation of the output's purpose and usage
2. **Value**: The output value
3. **Sensitive** (if applicable): Mark sensitive outputs

**Example:**

```hcl
output "vpc_id" {
  description = "The ID of the VPC. Use this to reference the VPC in other modules or configurations."
  value       = aws_vpc.main.id
}

output "database_endpoint" {
  description = "The connection endpoint for the database. Format: hostname:port. Use this to configure application database connections."
  value       = aws_db_instance.main.endpoint
}

output "database_password" {
  description = "The master password for the database. This is sensitive and should be stored securely."
  value       = aws_db_instance.main.password
  sensitive   = true
}
```

### 4. Invalid Output Examples

```hcl
# ❌ WRONG - No description
output "vpc_id" {
  value = aws_vpc.main.id
}

# ❌ WRONG - Meaningless description
output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}

# ❌ WRONG - Generic description
output "endpoint" {
  description = "Endpoint"
  value       = aws_db_instance.main.endpoint
}
```

---

## Resource Configuration

### 1. Required Resource Attributes

All resources must include:

- **Name/Identifier**: Meaningful, following naming conventions
- **Tags/Labels**: Required metadata (see Metadata and Tagging section)
- **Encryption**: Encryption at rest and in transit where applicable
- **Networking**: Private networking preferred; public access prohibited unless explicitly approved
- **Logging**: Logging and monitoring enabled
- **Backup**: Backup and disaster recovery configured

### 2. Encryption Requirements

**All data at rest must be encrypted:**

```hcl
# AWS RDS
resource "aws_db_instance" "main" {
  storage_encrypted = true
  kms_key_id       = var.kms_key_id
  # ...
}

# AWS ElastiCache
resource "aws_elasticache_replication_group" "main" {
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  auth_token                = var.redis_auth_token
  # ...
}

# Azure PostgreSQL
resource "azurerm_postgresql_flexible_server" "main" {
  # Encryption enabled by default
  # ...
}

# GCP Cloud SQL
resource "google_sql_database_instance" "main" {
  settings {
    disk_encryption_configuration {
      kms_key_name = var.kms_key_name
    }
  }
}
```

### 3. Network Security

**Public access must be prohibited:**

```hcl
# AWS RDS - No public access
resource "aws_db_instance" "main" {
  publicly_accessible = false
  # ...
}

# Azure PostgreSQL - No public access
resource "azurerm_postgresql_flexible_server" "main" {
  public_network_access_enabled = false
  # ...
}

# GCP Cloud SQL - No public IP
resource "google_sql_database_instance" "main" {
  settings {
    ip_configuration {
      ipv4_enabled    = false
      private_network = var.vpc_id
    }
  }
}
```

### 4. High Availability

**Production resources must be highly available:**

```hcl
# AWS RDS
resource "aws_db_instance" "main" {
  multi_az = var.environment == "prod" ? true : false
  # ...
}

# AWS ElastiCache
resource "aws_elasticache_replication_group" "main" {
  automatic_failover_enabled = true
  multi_az_enabled          = true
  # ...
}
```

---

## Metadata and Tagging

### 1. Required Metadata Fields

**All cloud resources must include these metadata fields:**

- `cost_center`: Cost center code for billing allocation
- `business_unit`: Business unit or department
- `environment`: Environment (dev, staging, prod)
- `owner`: Team or individual responsible for the resource
- `application`: Application name
- `project`: Project identifier
- `managed_by`: Always "terraform"

### 2. AWS Tags

```hcl
resource "aws_elasticache_replication_group" "main" {
  # ... other configuration ...
  
  tags = {
    Name          = "${var.environment}-${var.application}-redis"
    cost_center   = var.cost_center
    business_unit = var.business_unit
    environment   = var.environment
    owner         = var.owner
    application   = var.application
    project       = var.project
    managed_by    = "terraform"
  }
}
```

### 3. Azure Tags

```hcl
resource "azurerm_postgresql_flexible_server" "main" {
  # ... other configuration ...
  
  tags = {
    cost_center   = var.cost_center
    business_unit = var.business_unit
    environment   = var.environment
    owner         = var.owner
    application   = var.application
    project       = var.project
    managed_by    = "terraform"
  }
}
```

### 4. GCP Labels

**Note: GCP uses labels, not tags**

```hcl
resource "google_sql_database_instance" "main" {
  # ... other configuration ...
  
  labels = {
    cost_center   = var.cost_center
    business_unit = replace(var.business_unit, " ", "_")
    environment   = var.environment
    owner         = var.owner
    application   = var.application
    project       = var.project
    managed_by    = "terraform"
  }
}
```

### 5. Common Tags Module

**Use a locals block for common tags:**

```hcl
locals {
  common_tags = {
    cost_center   = var.cost_center
    business_unit = var.business_unit
    environment   = var.environment
    owner         = var.owner
    application   = var.application
    project       = var.project
    managed_by    = "terraform"
  }
}

resource "aws_vpc" "main" {
  # ...
  tags = merge(
    local.common_tags,
    {
      Name = "${var.environment}-${var.application}-vpc"
    }
  )
}
```

---

## Security Requirements

### 1. No Hardcoded Secrets

**Never hardcode secrets, passwords, API keys, or credentials:**

```hcl
# ❌ WRONG - Hardcoded password
resource "aws_db_instance" "main" {
  password = "MyP@ssw0rd123!"
}

# ❌ WRONG - Hardcoded API key
variable "api_key" {
  default = "sk-1234567890abcdef"
}

# ✅ CORRECT - Use variables and external secret management
resource "aws_db_instance" "main" {
  password = var.database_password  # Provided via environment variable or secret manager
}

data "aws_secretsmanager_secret_version" "db_password" {
  secret_id = var.secret_id
}

resource "aws_db_instance" "main" {
  password = jsondecode(data.aws_secretsmanager_secret_version.db_password.secret_string)["password"]
}
```

### 2. Sensitive Variables

**Mark sensitive variables as sensitive:**

```hcl
variable "database_password" {
  description = "Master password for the database instance"
  type        = string
  sensitive   = true
}
```

### 3. Security Groups and Firewall Rules

**Never allow unrestricted access (0.0.0.0/0):**

```hcl
# ❌ WRONG - Allows all IPs
resource "aws_security_group_rule" "allow_all" {
  type        = "ingress"
  from_port   = 3306
  to_port     = 3306
  protocol    = "tcp"
  cidr_blocks = ["0.0.0.0/0"]
}

# ✅ CORRECT - Restrict to specific CIDR blocks
resource "aws_security_group_rule" "allow_app" {
  type                     = "ingress"
  from_port                = 3306
  to_port                  = 3306
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.app.id
}
```

### 4. Logging and Monitoring

**Enable logging for all resources:**

```hcl
# AWS RDS
resource "aws_db_instance" "main" {
  enabled_cloudwatch_logs_exports = ["postgresql", "upgrade"]
  # ...
}

# AWS VPC Flow Logs
resource "aws_flow_log" "main" {
  vpc_id          = aws_vpc.main.id
  traffic_type    = "ALL"
  log_destination = aws_cloudwatch_log_group.vpc_flow_logs.arn
}
```

---

## Documentation Requirements

### 1. Module README

Every module must have a comprehensive README.md:

```markdown
# Module Name

## Description

Brief description of what this module does.

## Usage

```hcl
module "example" {
  source = "./modules/example"
  
  environment = "prod"
  vpc_id      = "vpc-12345"
}
```

## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.5.0 |
| aws | ~> 5.0 |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|----------|
| environment | Environment name | `string` | n/a | yes |

## Outputs

| Name | Description |
|------|-------------|
| vpc_id | VPC identifier |
```

### 2. Inline Comments

**Use comments to explain complex logic:**

```hcl
# Calculate the number of availability zones to use
# Production: Use all available AZs for high availability
# Non-production: Use 2 AZs to reduce costs
locals {
  az_count = var.environment == "prod" ? length(data.aws_availability_zones.available.names) : 2
}
```

---

## Module Standards

### 1. Module Composition

**Modules should be composable and reusable:**

- **Foundation Modules**: Core infrastructure (VPC, networking)
- **Product Modules**: Application-specific infrastructure
- **Service Modules**: Individual cloud services (RDS, ElastiCache, etc.)

### 2. Module Inputs

**Required vs. Optional:**

- Required inputs: No default value
- Optional inputs: Sensible default value

### 3. Module Outputs

**Output all useful values:**

```hcl
output "vpc_id" {
  description = "The ID of the VPC"
  value       = aws_vpc.main.id
}

output "private_subnet_ids" {
  description = "List of private subnet IDs"
  value       = aws_subnet.private[*].id
}

output "security_group_id" {
  description = "ID of the default security group"
  value       = aws_security_group.default.id
}
```

---

## Cloud-Specific Standards

### AWS

1. **Use AWS-managed KMS keys** for encryption where possible
2. **Enable VPC Flow Logs** for all VPCs
3. **Use Systems Manager Parameter Store or Secrets Manager** for secrets
4. **Enable CloudWatch logging** for all applicable resources
5. **Use IAM roles** instead of access keys

### Azure

1. **Always specify resource_group_name** explicitly
2. **Use Azure Key Vault** for secrets
3. **Enable diagnostic settings** for all resources
4. **Use managed identities** instead of service principals where possible
5. **Specify location** explicitly (don't rely on resource group location)

### GCP

1. **Use labels, not tags** for metadata
2. **Use Secret Manager** for secrets
3. **Enable Cloud Logging** for all resources
4. **Use service accounts** with minimal permissions
5. **Specify project explicitly** in all resources

---

## Compliance and Enforcement

### Review Agent Checks

The Review_Agent enforces these standards through:

1. **TFLint**: Terraform syntax and best practices
2. **TFSec**: Security misconfigurations
3. **Custom Checks**:
   - Naming conventions
   - Required metadata/tags/labels
   - Documentation completeness
   - Secret detection
   - Encryption validation

### Gate Criteria

**FAIL conditions:**
- CRITICAL severity findings (hardcoded secrets, critical security issues)
- HIGH severity findings (missing encryption, public access)

**WARNING conditions:**
- MEDIUM severity findings (missing metadata, naming violations)

**PASS conditions:**
- LOW and INFO findings only

---

## Version History

| Version | Date | Changes |
|---------|------|----------|
| 1.0.0 | 2024-01-10 | Initial release |

---

**For questions or clarifications, contact the Platform Engineering team.**
