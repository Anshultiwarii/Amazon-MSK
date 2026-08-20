# Azure PostgreSQL Public Network Access Hard-Mandate Policy
# Banking Hard-Mandate: Azure Database for PostgreSQL must not allow public network access

package terraform.azure.postgresql

import future.keywords.if
import future.keywords.in

# Policy metadata
policy_id := "SEC-AZURE-PG-001"
policy_name := "Azure PostgreSQL Must Not Allow Public Network Access"
policy_version := "1.0.0"
severity := "CRITICAL"
blocking := true

# Deny if PostgreSQL flexible server allows public network access
deny[msg] {
    resource := input.resource
    resource.type == "azurerm_postgresql_flexible_server"
    
    # Check if public network access is enabled
    has_public_network_access_enabled(resource)
    
    msg := {
        "policy_id": policy_id,
        "policy_name": policy_name,
        "policy_version": policy_version,
        "severity": severity,
        "blocking": blocking,
        "message": sprintf("Azure PostgreSQL flexible server '%s' allows public network access. This violates mandatory security policy.", [resource.address]),
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "public_network_access_enabled",
        "current_value": get_public_access_value(resource),
        "required_value": false,
        "remediation": "Set 'public_network_access_enabled = false' in the azurerm_postgresql_flexible_server resource. Use private endpoints for secure access."
    }
}

# Deny if PostgreSQL server (legacy) allows public network access
deny[msg] {
    resource := input.resource
    resource.type == "azurerm_postgresql_server"
    
    # Check if public network access is enabled
    has_public_network_access_enabled(resource)
    
    msg := {
        "policy_id": policy_id,
        "policy_name": policy_name,
        "policy_version": policy_version,
        "severity": severity,
        "blocking": blocking,
        "message": sprintf("Azure PostgreSQL server '%s' allows public network access. This violates mandatory security policy.", [resource.address]),
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "public_network_access_enabled",
        "current_value": get_public_access_value(resource),
        "required_value": false,
        "remediation": "Set 'public_network_access_enabled = false' in the azurerm_postgresql_server resource. Use private endpoints for secure access."
    }
}

# Helper functions
has_public_network_access_enabled(resource) if {
    resource.values.public_network_access_enabled == true
}

has_public_network_access_enabled(resource) if {
    resource.planned_values.public_network_access_enabled == true
}

# Default is true if not specified, which is a violation for production
has_public_network_access_enabled(resource) if {
    not resource.values.public_network_access_enabled
    not resource.planned_values.public_network_access_enabled
    input.environment == "PROD"
}

get_public_access_value(resource) := value {
    value := resource.values.public_network_access_enabled
} else := value {
    value := resource.planned_values.public_network_access_enabled
} else := "not_configured"
