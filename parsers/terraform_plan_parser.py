"""Terraform Plan JSON Parser and Validator.

This module parses and validates Terraform Plan JSON files to ensure
they contain sufficient information for compliance evaluation.
"""

import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class ValidationStatus(Enum):
    """Validation status for Terraform plans."""
    VALID = "VALID"
    INVALID = "INVALID"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


@dataclass
class PlanValidationResult:
    """Result of Terraform plan validation."""
    status: ValidationStatus
    message: str
    missing_fields: List[str]
    warnings: List[str]


@dataclass
class ParsedResource:
    """Parsed Terraform resource."""
    address: str
    resource_type: str
    provider: str
    mode: str  # 'managed' or 'data'
    change_action: Optional[str]  # 'create', 'update', 'delete', 'no-op'
    values: Dict[str, Any]
    planned_values: Optional[Dict[str, Any]]
    prior_values: Optional[Dict[str, Any]]


@dataclass
class ParsedTerraformPlan:
    """Parsed Terraform plan structure."""
    format_version: str
    terraform_version: Optional[str]
    resources: List[ParsedResource]
    provider_configs: Dict[str, Any]
    raw_plan: Dict[str, Any]


class TerraformPlanParser:
    """Parser for Terraform Plan JSON files."""

    REQUIRED_TOP_LEVEL_FIELDS = [
        "format_version",
        "planned_values",
        "resource_changes"
    ]

    def __init__(self):
        """Initialize the Terraform Plan Parser."""
        self.validation_warnings: List[str] = []

    def parse_plan_file(self, plan_path: str) -> Tuple[ParsedTerraformPlan, PlanValidationResult]:
        """Parse a Terraform plan JSON file.
        
        Args:
            plan_path: Path to the Terraform plan JSON file
            
        Returns:
            Tuple of (ParsedTerraformPlan, PlanValidationResult)
        """
        try:
            with open(plan_path, 'r', encoding='utf-8') as f:
                plan_data = json.load(f)
        except FileNotFoundError:
            return None, PlanValidationResult(
                status=ValidationStatus.INVALID,
                message=f"Plan file not found: {plan_path}",
                missing_fields=[],
                warnings=[]
            )
        except json.JSONDecodeError as e:
            return None, PlanValidationResult(
                status=ValidationStatus.INVALID,
                message=f"Invalid JSON: {str(e)}",
                missing_fields=[],
                warnings=[]
            )

        return self.parse_plan_data(plan_data)

    def parse_plan_data(self, plan_data: Dict[str, Any]) -> Tuple[ParsedTerraformPlan, PlanValidationResult]:
        """Parse Terraform plan data from a dictionary.
        
        Args:
            plan_data: Terraform plan as a dictionary
            
        Returns:
            Tuple of (ParsedTerraformPlan, PlanValidationResult)
        """
        self.validation_warnings = []
        
        # Validate plan structure
        validation_result = self._validate_plan_structure(plan_data)
        if validation_result.status != ValidationStatus.VALID:
            return None, validation_result

        # Extract basic information
        format_version = plan_data.get("format_version", "unknown")
        terraform_version = plan_data.get("terraform_version")

        # Parse provider configurations
        provider_configs = self._parse_provider_configs(plan_data)

        # Parse resources
        resources = self._parse_resources(plan_data)

        parsed_plan = ParsedTerraformPlan(
            format_version=format_version,
            terraform_version=terraform_version,
            resources=resources,
            provider_configs=provider_configs,
            raw_plan=plan_data
        )

        final_validation = PlanValidationResult(
            status=ValidationStatus.VALID,
            message="Plan parsed successfully",
            missing_fields=[],
            warnings=self.validation_warnings
        )

        return parsed_plan, final_validation

    def _validate_plan_structure(self, plan_data: Dict[str, Any]) -> PlanValidationResult:
        """Validate that the plan has required structure.
        
        Args:
            plan_data: Terraform plan dictionary
            
        Returns:
            PlanValidationResult
        """
        missing_fields = []
        
        for field in self.REQUIRED_TOP_LEVEL_FIELDS:
            if field not in plan_data:
                missing_fields.append(field)

        if missing_fields:
            return PlanValidationResult(
                status=ValidationStatus.INSUFFICIENT_DATA,
                message=f"Missing required fields: {', '.join(missing_fields)}",
                missing_fields=missing_fields,
                warnings=[]
            )

        # Check if there are any resources
        resource_changes = plan_data.get("resource_changes", [])
        planned_values = plan_data.get("planned_values", {})
        
        if not resource_changes and not planned_values.get("root_module", {}).get("resources"):
            self.validation_warnings.append("No resources found in plan")

        return PlanValidationResult(
            status=ValidationStatus.VALID,
            message="Plan structure is valid",
            missing_fields=[],
            warnings=self.validation_warnings
        )

    def _parse_provider_configs(self, plan_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse provider configurations from the plan.
        
        Args:
            plan_data: Terraform plan dictionary
            
        Returns:
            Dictionary of provider configurations
        """
        config = plan_data.get("configuration", {})
        provider_config = config.get("provider_config", {})
        
        return provider_config

    def _parse_resources(self, plan_data: Dict[str, Any]) -> List[ParsedResource]:
        """Parse resources from the Terraform plan.
        
        Args:
            plan_data: Terraform plan dictionary
            
        Returns:
            List of ParsedResource objects
        """
        resources = []
        
        # Parse from resource_changes (preferred)
        resource_changes = plan_data.get("resource_changes", [])
        for rc in resource_changes:
            resource = self._parse_resource_change(rc)
            if resource:
                resources.append(resource)

        # Also parse from planned_values if available
        planned_values = plan_data.get("planned_values", {})
        root_module = planned_values.get("root_module", {})
        
        # Add resources from planned_values that might not be in resource_changes
        for pv_resource in root_module.get("resources", []):
            address = pv_resource.get("address")
            # Check if already parsed from resource_changes
            if not any(r.address == address for r in resources):
                resource = self._parse_planned_value_resource(pv_resource)
                if resource:
                    resources.append(resource)

        return resources

    def _parse_resource_change(self, resource_change: Dict[str, Any]) -> Optional[ParsedResource]:
        """Parse a single resource from resource_changes.
        
        Args:
            resource_change: Resource change dictionary
            
        Returns:
            ParsedResource or None
        """
        try:
            address = resource_change.get("address", "")
            resource_type = resource_change.get("type", "")
            provider_name = resource_change.get("provider_name", "")
            mode = resource_change.get("mode", "managed")
            
            change = resource_change.get("change", {})
            actions = change.get("actions", [])
            change_action = actions[0] if actions else "no-op"
            
            # Get values
            after = change.get("after", {})
            before = change.get("before", {})
            after_unknown = change.get("after_unknown", {})
            
            return ParsedResource(
                address=address,
                resource_type=resource_type,
                provider=provider_name,
                mode=mode,
                change_action=change_action,
                values=after if after else {},
                planned_values=after,
                prior_values=before
            )
        except Exception as e:
            self.validation_warnings.append(f"Error parsing resource change: {str(e)}")
            return None

    def _parse_planned_value_resource(self, pv_resource: Dict[str, Any]) -> Optional[ParsedResource]:
        """Parse a resource from planned_values.
        
        Args:
            pv_resource: Planned value resource dictionary
            
        Returns:
            ParsedResource or None
        """
        try:
            address = pv_resource.get("address", "")
            resource_type = pv_resource.get("type", "")
            provider_name = pv_resource.get("provider_name", "")
            mode = pv_resource.get("mode", "managed")
            values = pv_resource.get("values", {})
            
            return ParsedResource(
                address=address,
                resource_type=resource_type,
                provider=provider_name,
                mode=mode,
                change_action="no-op",  # Default for planned_values
                values=values,
                planned_values=values,
                prior_values=None
            )
        except Exception as e:
            self.validation_warnings.append(f"Error parsing planned value resource: {str(e)}")
            return None

    def get_resource_by_address(self, parsed_plan: ParsedTerraformPlan, address: str) -> Optional[ParsedResource]:
        """Get a specific resource by its address.
        
        Args:
            parsed_plan: Parsed Terraform plan
            address: Resource address
            
        Returns:
            ParsedResource or None
        """
        for resource in parsed_plan.resources:
            if resource.address == address:
                return resource
        return None

    def get_resources_by_type(self, parsed_plan: ParsedTerraformPlan, resource_type: str) -> List[ParsedResource]:
        """Get all resources of a specific type.
        
        Args:
            parsed_plan: Parsed Terraform plan
            resource_type: Resource type (e.g., 'google_container_cluster')
            
        Returns:
            List of ParsedResource objects
        """
        return [r for r in parsed_plan.resources if r.resource_type == resource_type]

    def get_resources_by_provider(self, parsed_plan: ParsedTerraformPlan, provider: str) -> List[ParsedResource]:
        """Get all resources from a specific provider.
        
        Args:
            parsed_plan: Parsed Terraform plan
            provider: Provider name (e.g., 'google', 'aws', 'azurerm')
            
        Returns:
            List of ParsedResource objects
        """
        return [r for r in parsed_plan.resources if provider in r.provider.lower()]
