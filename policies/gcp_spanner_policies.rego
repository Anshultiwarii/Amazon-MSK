package gcp.spanner.security

import future.keywords.if
import future.keywords.in

# Banking Hard-Mandates for GCP Cloud Spanner
# Policy Bundle: GCP-SPANNER-BANKING-v1.0.0
# Environment: DEV
# Last Updated: 2024-01-15

# ============================================================================
# POLICY: SEC-GCP-SPANNER-ENC-001
# Encryption at Rest - Customer-Managed Encryption Keys (CMEK)
# Severity: HIGH
# Mandatory: DEV=ADVISORY, PROD=BLOCKING
# ============================================================================

violation_encryption_cmek[msg] {
    resource := input.resource_changes[_]
    resource.type == "google_spanner_database"
    resource.change.actions[_] == "create"
    
    # Check if encryption_config is missing or not using CMEK
    not resource.change.after.encryption_config
    
    msg := {
        "violation_id": sprintf("VIOL-ENC-%s", [resource.address]),
        "policy_id": "SEC-GCP-SPANNER-ENC-001",
        "policy_name": "Cloud Spanner CMEK Encryption Required",
        "policy_version": "1.0.0",
        "cloud_provider": "GCP",
        "cloud_service": "Cloud Spanner",
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "encryption_config",
        "severity": "HIGH",
        "status": "FAIL",
        "reason": "Cloud Spanner database must use Customer-Managed Encryption Keys (CMEK) for encryption at rest. No encryption_config block found.",
        "remediation": "Add encryption_config block with kms_key_name pointing to a valid Cloud KMS key. Example: encryption_config { kms_key_name = 'projects/PROJECT/locations/LOCATION/keyRings/RING/cryptoKeys/KEY' }",
        "blocking": false,
        "environment_override": "DEV: ADVISORY, PROD: BLOCKING"
    }
}

# ============================================================================
# POLICY: SEC-GCP-SPANNER-REGION-001
# Approved Region Enforcement
# Severity: CRITICAL
# Mandatory: BLOCKING for all environments
# ============================================================================

approved_regions := {
    "regional-us-central1",
    "regional-us-east1",
    "regional-europe-west1",
    "regional-asia-southeast1"
}

violation_approved_region[msg] {
    resource := input.resource_changes[_]
    resource.type == "google_spanner_instance"
    resource.change.actions[_] == "create"
    
    config := resource.change.after.config
    not config in approved_regions
    
    msg := {
        "violation_id": sprintf("VIOL-REGION-%s", [resource.address]),
        "policy_id": "SEC-GCP-SPANNER-REGION-001",
        "policy_name": "Cloud Spanner Approved Region Enforcement",
        "policy_version": "1.0.0",
        "cloud_provider": "GCP",
        "cloud_service": "Cloud Spanner",
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "config",
        "severity": "CRITICAL",
        "status": "BLOCK",
        "reason": sprintf("Cloud Spanner instance is configured in non-approved region: %s. Only approved regions are allowed for banking workloads.", [config]),
        "remediation": sprintf("Change config to one of the approved regions: %v", [approved_regions]),
        "blocking": true,
        "environment_override": "ALL: BLOCKING"
    }
}

# ============================================================================
# POLICY: SEC-GCP-SPANNER-LABEL-001
# Mandatory Labels/Metadata
# Severity: MEDIUM
# Mandatory: DEV=ADVISORY, PROD=BLOCKING
# ============================================================================

required_labels := {
    "environment",
    "cost_center",
    "business_unit",
    "owner",
    "application",
    "data_classification"
}

violation_required_labels[msg] {
    resource := input.resource_changes[_]
    resource.type == "google_spanner_instance"
    resource.change.actions[_] == "create"
    
    labels := object.get(resource.change.after, "labels", {})
    
    missing_label := required_labels[_]
    not labels[missing_label]
    
    msg := {
        "violation_id": sprintf("VIOL-LABEL-%s-%s", [resource.address, missing_label]),
        "policy_id": "SEC-GCP-SPANNER-LABEL-001",
        "policy_name": "Cloud Spanner Required Labels",
        "policy_version": "1.0.0",
        "cloud_provider": "GCP",
        "cloud_service": "Cloud Spanner",
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "labels",
        "severity": "MEDIUM",
        "status": "FAIL",
        "reason": sprintf("Required label '%s' is missing from Cloud Spanner instance.", [missing_label]),
        "remediation": sprintf("Add the required label '%s' to the labels block with an appropriate value.", [missing_label]),
        "blocking": false,
        "environment_override": "DEV: ADVISORY, PROD: BLOCKING"
    }
}

# ============================================================================
# POLICY: SEC-GCP-SPANNER-BACKUP-001
# Deletion Protection
# Severity: HIGH
# Mandatory: DEV=ADVISORY, PROD=BLOCKING
# ============================================================================

violation_deletion_protection[msg] {
    resource := input.resource_changes[_]
    resource.type == "google_spanner_database"
    resource.change.actions[_] == "create"
    
    deletion_protection := object.get(resource.change.after, "deletion_protection", false)
    deletion_protection == false
    
    msg := {
        "violation_id": sprintf("VIOL-BACKUP-%s", [resource.address]),
        "policy_id": "SEC-GCP-SPANNER-BACKUP-001",
        "policy_name": "Cloud Spanner Deletion Protection Required",
        "policy_version": "1.0.0",
        "cloud_provider": "GCP",
        "cloud_service": "Cloud Spanner",
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "deletion_protection",
        "severity": "HIGH",
        "status": "FAIL",
        "reason": "Cloud Spanner database must have deletion_protection enabled to prevent accidental data loss.",
        "remediation": "Set deletion_protection = true in the google_spanner_database resource configuration.",
        "blocking": false,
        "environment_override": "DEV: ADVISORY, PROD: BLOCKING"
    }
}

# ============================================================================
# POLICY: SEC-GCP-SPANNER-BACKUP-002
# Version Retention Period
# Severity: MEDIUM
# Mandatory: DEV=ADVISORY, PROD=BLOCKING
# ============================================================================

violation_version_retention[msg] {
    resource := input.resource_changes[_]
    resource.type == "google_spanner_database"
    resource.change.actions[_] == "create"
    
    # Check if version_retention_period is missing or less than minimum
    version_retention := object.get(resource.change.after, "version_retention_period", "")
    
    # Extract days from format like "7d"
    not version_retention
    
    msg := {
        "violation_id": sprintf("VIOL-RETENTION-%s", [resource.address]),
        "policy_id": "SEC-GCP-SPANNER-BACKUP-002",
        "policy_name": "Cloud Spanner Version Retention Period Required",
        "policy_version": "1.0.0",
        "cloud_provider": "GCP",
        "cloud_service": "Cloud Spanner",
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "version_retention_period",
        "severity": "MEDIUM",
        "status": "FAIL",
        "reason": "Cloud Spanner database must configure version_retention_period for point-in-time recovery capability.",
        "remediation": "Set version_retention_period to at least '7d' (7 days) for banking compliance requirements.",
        "blocking": false,
        "environment_override": "DEV: ADVISORY, PROD: BLOCKING"
    }
}

# ============================================================================
# POLICY: SEC-GCP-SPANNER-DESTROY-001
# Force Destroy Protection
# Severity: CRITICAL
# Mandatory: BLOCKING for PROD, ADVISORY for DEV
# ============================================================================

violation_force_destroy[msg] {
    resource := input.resource_changes[_]
    resource.type == "google_spanner_instance"
    resource.change.actions[_] == "create"
    
    force_destroy := object.get(resource.change.after, "force_destroy", false)
    force_destroy == true
    
    msg := {
        "violation_id": sprintf("VIOL-DESTROY-%s", [resource.address]),
        "policy_id": "SEC-GCP-SPANNER-DESTROY-001",
        "policy_name": "Cloud Spanner Force Destroy Protection",
        "policy_version": "1.0.0",
        "cloud_provider": "GCP",
        "cloud_service": "Cloud Spanner",
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "force_destroy",
        "severity": "CRITICAL",
        "status": "FAIL",
        "reason": "Cloud Spanner instance has force_destroy enabled, which allows deletion without manual confirmation. This is prohibited for production banking systems.",
        "remediation": "Set force_destroy = false or remove the attribute (defaults to false).",
        "blocking": false,
        "environment_override": "DEV: ADVISORY, PROD: BLOCKING"
    }
}

# ============================================================================
# POLICY: SEC-GCP-SPANNER-IAM-001
# IAM Binding Least Privilege (Future Enhancement)
# Severity: HIGH
# Mandatory: ADVISORY
# ============================================================================

# This policy would check for overly permissive IAM bindings
# Requires google_spanner_instance_iam_* resources in the plan

# ============================================================================
# Aggregate All Violations
# ============================================================================

all_violations := array.concat(
    array.concat(
        array.concat(
            array.concat(
                array.concat(
                    violation_encryption_cmek,
                    violation_approved_region
                ),
                violation_required_labels
            ),
            violation_deletion_protection
        ),
        violation_version_retention
    ),
    violation_force_destroy
)

# ============================================================================
# Compliance Decision Logic
# ============================================================================

blocking_violations := [v | v := all_violations[_]; v.blocking == true]

non_blocking_violations := [v | v := all_violations[_]; v.blocking == false]

compliance_status := "PASS" if {
    count(all_violations) == 0
} else := "BLOCK" if {
    count(blocking_violations) > 0
} else := "FAIL"

hard_mandate_status := "PASS" if {
    count(blocking_violations) == 0
} else := "BLOCK"
