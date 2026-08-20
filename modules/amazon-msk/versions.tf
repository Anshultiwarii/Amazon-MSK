# Terraform and Provider Version Constraints
# Module: Amazon MSK (Managed Streaming for Apache Kafka)
# Version: 1.0.0
# Cloud Provider: AWS
# Terraform Provider: hashicorp/aws

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.0.0, < 6.0.0"
    }
  }
}
