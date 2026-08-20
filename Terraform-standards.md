# Terraform Standards

## Version

**Version:** 1.0.0  
**Last Updated:** 2024-01-09  
**Maintained By:** Platform Engineering Team

---

## Purpose

This document defines the Terraform coding standards, naming conventions, security requirements, and best practices for infrastructure-as-code implementations across AWS, Azure, and GCP.

All Terraform code must comply with these standards to pass the Review Agent static code analysis gate.

---

## 1. Terraform Coding Standards

### 1.1 File Organization

```
module/
├── main.tf           # Primary resource definitions
├── variables.tf      # Input variable declarations
├── outputs.tf        # Output value declarations
├── versions.tf       # Terraform and provider version constraints
├── locals.tf         # Local value definitions (optional)
├── data.tf           # Data source definitions (optional)
├── README.md         # Module documentation
└── examples/         # Usage examples (optional)
    └── basic/
        ├── main.tf
        └── variables.tf
```

### 1.2 Terraform Version

- **Minimum Version:** Terraform 1.0.0 or higher
- Always specify required Terraform version in `versions.tf`

```hcl
terraform {
  required_version = ">= 1.0.0"
}
```

### 1.3 Provider Configuration

- Always specify provider versions using version constraints
- Use pessimistic version constraints (`~>`) for stability

```hcl
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}
```

---

## 2. Naming Conventions

### 2.1 Terraform Identifiers

**Rule:** All Terraform identifiers (variables, outputs, locals, resource names) must use `lowercase_with_underscores`.

**Valid:**
```hcl
variable "cluster_name" {}
variable "vpc_id" {}
output "endpoint_url" {}
local "common_tags" {}
resource "aws_msk_cluster" "kafka_cluster" {}
```

**Invalid:**
```hcl
variable "ClusterName" {}        # CamelCase not allowed
variable "cluster-name" {}       # Hyphens not allowed
output "EndpointURL" {}          # CamelCase not allowed
```

### 2.2 Cloud Resource Names

#### AWS Resources

**Pattern:** `{prefix}-{environment}-{service}-{identifier}`

**Rules:**
- Lowercase letters, numbers, and hyphens only
- Must start with a letter
- Must include environment identifier: `dev`, `test`, `stage`, `prod`
- Maximum 63 characters

**Examples:**
```hcl
name = "mybank-prod-msk-kafka-cluster"
name = "mybank-dev-rds-postgres-primary"
name = "mybank-stage-eks-cluster-main"
```

#### Azure Resources

**Pattern:** `{prefix}-{environment}-{service}-{identifier}`

**Rules:**
- Lowercase letters, numbers, and hyphens only
- Must start with a letter
- Must include environment identifier
- Maximum 63 characters

**Examples:**
```hcl
name = "mybank-prod-aks-cluster"
name = "mybank-dev-postgresql-server"
name = "mybank-stage-redis-cache"
```

#### GCP Resources

**Pattern:** `{prefix}-{environment}-{service}-{identifier}`

**Rules:**
- Lowercase letters, numbers, and hyphens only
- Must start with a letter
- Maximum 63 characters

**Examples:**
```hcl
name = "mybank-prod-gke-cluster"
name = "mybank-dev-cloudsql-instance"
name = "mybank-stage-memorystore-redis"
```

---

## 3. Documentation Requirements

### 3.1 Variable Documentation

**Rule:** Every variable must have a meaningful description.

**Minimum Description Length:** 10 characters

**Valid:**
```hcl
variable "cluster_name" {
  description = "Name of the MSK cluster to be created"
  type        = string
}

variable "vpc_id" {
  description = "ID of the VPC where the cluster will be deployed"
  type        = string
}
```

**Invalid:**
```hcl
variable "cluster_name" {
  # Missing description
  type = string
}

variable "vpc_id" {
  description = "VPC"  # Too short, not meaningful
  type        = string
}

variable "environment" {
  description = "value"  # Placeholder, not meaningful
  type        = string
}
```

### 3.2 Output Documentation

**Rule:** Every output must have a meaningful description.

**Valid:**
```hcl
output "cluster_arn" {
  description = "ARN of the MSK cluster for use in IAM policies and cross-stack references"
  value       = aws_msk_cluster.this.arn
}

output "bootstrap_brokers" {
  description = "Comma-separated list of bootstrap broker endpoints for client connections"
  value       = aws_msk_cluster.this.bootstrap_brokers
}
```

**Invalid:**
```hcl
output "cluster_arn" {
  # Missing description
  value = aws_msk_cluster.this.arn
}

output "bootstrap_brokers" {
  description = "brokers"  # Too short
  value       = aws_msk_cluster.this.bootstrap_brokers
}
```

### 3.3 Module Documentation

**Rule:** Every module must have a `README.md` file.

**Required Sections:**
- Module description and purpose
- Usage examples
- Input variables table
- Output values table
- Requirements (Terraform version, providers)

---

## 4. Security Requirements

### 4.1 No Hardcoded Secrets

**Rule:** Never hardcode secrets, credentials, API keys, or sensitive data in Terraform code.

**Prohibited:**
```hcl
variable "database_password" {
  default = "MySecretPassword123"  # NEVER DO THIS
}

resource "aws_db_instance" "example" {
  password = "hardcoded-password"  # NEVER DO THIS
}
```

**Allowed:**
```hcl
variable "database_password" {
  description = "Database master password (provided via secure parameter store)"
  type        = string
  sensitive   = true
}

data "aws_secretsmanager_secret_version" "db_password" {
  secret_id = "prod/database/password"
}

resource "aws_db_instance" "example" {
  password = data.aws_secretsmanager_secret_version.db_password.secret_string
}
```

### 4.2 Encryption

**Rule:** Encryption must be enabled for all data at rest and in transit.

**Required:**
```hcl
resource "aws_msk_cluster" "example" {
  encryption_info {
    encryption_in_transit {
      client_broker = "TLS"
      in_cluster    = true
    }
    encryption_at_rest_kms_key_arn = aws_kms_key.msk.arn
  }
}

resource "aws_db_instance" "example" {
  storage_encrypted = true
  kms_key_id        = aws_kms_key.rds.arn
}
```

### 4.3 Public Access

**Rule:** Public access must be disabled unless explicitly required and documented.

**Default (Secure):**
```hcl
resource "aws_db_instance" "example" {
  publicly_accessible = false  # Default, secure
}

resource "aws_s3_bucket_public_access_block" "example" {
  bucket = aws_s3_bucket.example.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
```

### 4.4 Logging and Monitoring

**Rule:** Enable logging for all supported resources.

**Required:**
```hcl
resource "aws_msk_cluster" "example" {
  logging_info {
    broker_logs {
      cloudwatch_logs {
        enabled   = true
        log_group = aws_cloudwatch_log_group.msk.name
      }
    }
  }
}
```

---

## 5. Cost-Center Metadata Policy

### 5.1 Required Metadata

**Rule:** All cloud resources must include the following metadata/tags/labels:

1. `cost_center` - Cost center code for billing allocation
2. `business_unit` - Business unit or department
3. `environment` - Environment (dev, test, stage, prod)
4. `owner` - Email or team responsible for the resource
5. `application` - Application or service name
6. `project` - Project identifier

### 5.2 AWS Tags

**Required:**
```hcl
resource "aws_msk_cluster" "example" {
  cluster_name = "mybank-prod-msk-cluster"
  
  tags = {
    cost_center   = "CC-12345"
    business_unit = "Engineering"
    environment   = "prod"
    owner         = "platform-team@mybank.com"
    application   = "event-streaming"
    project       = "data-platform"
  }
}
```

### 5.3 Azure Tags

**Required:**
```hcl
resource "azurerm_kubernetes_cluster" "example" {
  name                = "mybank-prod-aks-cluster"
  resource_group_name = azurerm_resource_group.example.name
  location            = azurerm_resource_group.example.location
  
  tags = {
    cost_center   = "CC-12345"
    business_unit = "Engineering"
    environment   = "prod"
    owner         = "platform-team@mybank.com"
    application   = "container-platform"
    project       = "kubernetes"
  }
}
```

### 5.4 GCP Labels

**Required:**
```hcl
resource "google_container_cluster" "example" {
  name     = "mybank-prod-gke-cluster"
  location = "us-central1"
  
  resource_labels = {
    cost_center   = "cc-12345"
    business_unit = "engineering"
    environment   = "prod"
    owner         = "platform-team"
    application   = "container-platform"
    project       = "kubernetes"
  }
}
```

**Note:** GCP labels must be lowercase and use underscores or hyphens.

### 5.5 Metadata Propagation

**Rule:** Modules must accept and propagate metadata to all child resources.

**Example:**
```hcl
variable "tags" {
  description = "Common tags to apply to all resources"
  type        = map(string)
  default     = {}
}

resource "aws_msk_cluster" "this" {
  cluster_name = var.cluster_name
  
  tags = merge(
    var.tags,
    {
      Name = var.cluster_name
    }
  )
}
```

---

## 6. Best Practices

### 6.1 Variable Types

**Rule:** Always specify variable types.

```hcl
variable "cluster_name" {
  description = "Name of the cluster"
  type        = string
}

variable "broker_node_count" {
  description = "Number of broker nodes"
  type        = number
  default     = 3
}

variable "subnet_ids" {
  description = "List of subnet IDs"
  type        = list(string)
}

variable "tags" {
  description = "Resource tags"
  type        = map(string)
  default     = {}
}
```

### 6.2 Sensitive Variables

**Rule:** Mark sensitive variables with `sensitive = true`.

```hcl
variable "database_password" {
  description = "Database master password"
  type        = string
  sensitive   = true
}
```

### 6.3 Default Values

**Rule:** Provide sensible defaults where appropriate.

```hcl
variable "environment" {
  description = "Environment name"
  type        = string
  default     = "dev"
  
  validation {
    condition     = contains(["dev", "test", "stage", "prod"], var.environment)
    error_message = "Environment must be dev, test, stage, or prod."
  }
}
```

### 6.4 Resource Lifecycle

**Rule:** Use lifecycle rules to prevent accidental deletion of critical resources.

```hcl
resource "aws_db_instance" "example" {
  # ... configuration ...
  
  lifecycle {
    prevent_destroy = true
  }
}
```

### 6.5 Formatting

**Rule:** Use `terraform fmt` to format all Terraform files.

```bash
terraform fmt -recursive
```

---

## 7. Prohibited Patterns

### 7.1 Deprecated Resources

- Do not use deprecated Terraform resources or arguments
- Check provider documentation for deprecation notices

### 7.2 Inline Policies

**Avoid:** Inline IAM policies (AWS)

**Preferred:** Use separate policy resources

```hcl
# Preferred
resource "aws_iam_role" "example" {
  name = "example-role"
}

resource "aws_iam_role_policy_attachment" "example" {
  role       = aws_iam_role.example.name
  policy_arn = aws_iam_policy.example.arn
}
```

### 7.3 Hardcoded Values

**Avoid:** Hardcoded region, account IDs, or environment-specific values

**Preferred:** Use variables or data sources

```hcl
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

locals {
  account_id = data.aws_caller_identity.current.account_id
  region     = data.aws_region.current.name
}
```

---

## 8. Review Agent Compliance

All Terraform code will be reviewed by the **Review Agent** which enforces:

1. **Static Analysis:** TFLint, TFSec, Terraform validate
2. **Security Scanning:** Secret detection, insecure configurations
3. **Naming Validation:** Terraform identifiers and cloud resource names
4. **Metadata Validation:** Cost-Center Metadata Policy compliance
5. **Documentation Validation:** Variable and output descriptions

### Gate Status

- **PASS:** Code meets all standards
- **FAIL:** Blocking issues found (CRITICAL or HIGH severity)
- **ADVISORY:** Informational findings only

### Severity Levels

- **CRITICAL:** Hardcoded secrets, critical security issues → Blocks deployment
- **HIGH:** Missing encryption, missing required metadata → Blocks deployment
- **MEDIUM:** Naming violations, missing documentation → Warning
- **LOW:** Minor code quality issues → Informational
- **INFO:** Best practice recommendations → Informational

---

## 9. Exceptions and Waivers

Exceptions to these standards require:

1. Written justification
2. Security review (for security-related exceptions)
3. Approval from Platform Engineering team
4. Documentation in code comments

**Example:**
```hcl
# EXCEPTION APPROVED: SEC-2024-001
# Justification: Public access required for CDN integration
# Approved by: security-team@mybank.com
# Expiration: 2024-12-31
resource "aws_s3_bucket" "cdn_origin" {
  # ... configuration with public access ...
}
```

---

## 10. References

- [Terraform Best Practices](https://www.terraform.io/docs/cloud/guides/recommended-practices/index.html)
- [AWS Tagging Best Practices](https://docs.aws.amazon.com/general/latest/gr/aws_tagging.html)
- [Azure Naming Conventions](https://docs.microsoft.com/en-us/azure/cloud-adoption-framework/ready/azure-best-practices/naming-and-tagging)
- [GCP Resource Naming](https://cloud.google.com/resource-manager/docs/creating-managing-labels)

---

## Document History

| Version | Date       | Author              | Changes                     |
|---------|------------|---------------------|-----------------------------||
| 1.0.0   | 2024-01-09 | Platform Engineering | Initial version             |

---

**For questions or clarifications, contact:** platform-engineering@mybank.com
