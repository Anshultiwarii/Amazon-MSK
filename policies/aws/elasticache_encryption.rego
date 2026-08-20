# AWS ElastiCache Encryption Hard-Mandate Policy
# Banking Hard-Mandate: ElastiCache must have encryption at rest enabled

package terraform.aws.elasticache

import future.keywords.if
import future.keywords.in

# Policy metadata
policy_id := "SEC-AWS-ENC-001"
policy_name := "ElastiCache Must Have Encryption At Rest Enabled"
policy_version := "1.0.0"
severity := "CRITICAL"
blocking := true

# Deny if ElastiCache replication group does not have encryption at rest
deny[msg] {
    resource := input.resource
    resource.type == "aws_elasticache_replication_group"
    
    # Check if encryption at rest is disabled
    not has_encryption_at_rest_enabled(resource)
    
    msg := {
        "policy_id": policy_id,
        "policy_name": policy_name,
        "policy_version": policy_version,
        "severity": severity,
        "blocking": blocking,
        "message": sprintf("ElastiCache replication group '%s' does not have encryption at rest enabled. This is a mandatory security requirement.", [resource.address]),
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "at_rest_encryption_enabled",
        "current_value": get_encryption_value(resource),
        "required_value": true,
        "remediation": "Add 'at_rest_encryption_enabled = true' to the aws_elasticache_replication_group resource configuration."
    }
}

# Deny if ElastiCache replication group does not have transit encryption
deny[msg] {
    resource := input.resource
    resource.type == "aws_elasticache_replication_group"
    
    # Check if transit encryption is disabled
    not has_transit_encryption_enabled(resource)
    
    msg := {
        "policy_id": "SEC-AWS-ENC-002",
        "policy_name": "ElastiCache Must Have Transit Encryption Enabled",
        "policy_version": policy_version,
        "severity": severity,
        "blocking": blocking,
        "message": sprintf("ElastiCache replication group '%s' does not have transit encryption enabled.", [resource.address]),
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "transit_encryption_enabled",
        "current_value": get_transit_encryption_value(resource),
        "required_value": true,
        "remediation": "Add 'transit_encryption_enabled = true' to the aws_elasticache_replication_group resource configuration."
    }
}

# Helper functions
has_encryption_at_rest_enabled(resource) if {
    resource.values.at_rest_encryption_enabled == true
}

has_encryption_at_rest_enabled(resource) if {
    resource.planned_values.at_rest_encryption_enabled == true
}

has_transit_encryption_enabled(resource) if {
    resource.values.transit_encryption_enabled == true
}

has_transit_encryption_enabled(resource) if {
    resource.planned_values.transit_encryption_enabled == true
}

get_encryption_value(resource) := value {
    value := resource.values.at_rest_encryption_enabled
} else := value {
    value := resource.planned_values.at_rest_encryption_enabled
} else := false

get_transit_encryption_value(resource) := value {
    value := resource.values.transit_encryption_enabled
} else := value {
    value := resource.planned_values.transit_encryption_enabled
} else := false
