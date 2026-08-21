# Terraform and Provider Version Constraints
# Module: terraform-gcp-alloydb
# Version: 1.0.0
# Cloud Provider: GCP
# Cloud Service: Google AlloyDB for PostgreSQL

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.0.0, < 6.0.0"
    }
    
    random = {
      source  = "hashicorp/random"
      version = ">= 3.5.0"
    }
  }
}
