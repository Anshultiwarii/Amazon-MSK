# GCP GKE Shielded Nodes Hard-Mandate Policy
# Banking Hard-Mandate: No GKE cluster without Shielded Nodes enabled

package terraform.gcp.gke

import future.keywords.if
import future.keywords.in

# Policy metadata
policy_id := "SEC-GCP-GKE-001"
policy_name := "GKE Cluster Must Have Shielded Nodes Enabled"
policy_version := "1.0.0"
severity := "CRITICAL"
blocking := true

# Deny if GKE cluster does not have shielded nodes enabled
deny[msg] {
    resource := input.resource
    resource.type == "google_container_cluster"
    
    # Check if shielded nodes are disabled or not configured
    not has_shielded_nodes_enabled(resource)
    
    msg := {
        "policy_id": policy_id,
        "policy_name": policy_name,
        "policy_version": policy_version,
        "severity": severity,
        "blocking": blocking,
        "message": sprintf("GKE cluster '%s' does not have Shielded Nodes enabled. This is a mandatory security requirement.", [resource.address]),
        "resource_address": resource.address,
        "resource_type": resource.type,
        "attribute": "enable_shielded_nodes",
        "current_value": get_shielded_nodes_value(resource),
        "required_value": true,
        "remediation": "Add 'enable_shielded_nodes = true' to the google_container_cluster resource configuration."
    }
}

# Helper function to check if shielded nodes are enabled
has_shielded_nodes_enabled(resource) if {
    resource.values.enable_shielded_nodes == true
}

has_shielded_nodes_enabled(resource) if {
    resource.planned_values.enable_shielded_nodes == true
}

# Helper function to get current shielded nodes value
get_shielded_nodes_value(resource) := value {
    value := resource.values.enable_shielded_nodes
} else := value {
    value := resource.planned_values.enable_shielded_nodes
} else := "not_configured"
