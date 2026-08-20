"""OPA (Open Policy Agent) Policy Engine Integration.

This module provides integration with OPA for policy evaluation using Rego.
It supports both embedded evaluation (using Python Rego libraries) and
external OPA server evaluation.
"""

import json
import subprocess
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum
import tempfile
import os


class PolicyResult(Enum):
    """Policy evaluation result."""
    PASS = "PASS"
    FAIL = "FAIL"
    BLOCK = "BLOCK"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNABLE_TO_EVALUATE = "UNABLE_TO_EVALUATE"


class Severity(Enum):
    """Violation severity levels."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


@dataclass
class PolicyEvaluation:
    """Result of a single policy evaluation."""
    policy_id: str
    policy_name: str
    policy_version: str
    result: PolicyResult
    severity: Severity
    resource_address: str
    resource_type: str
    message: str
    details: Dict[str, Any]
    remediation: Optional[str] = None


@dataclass
class PolicyBundle:
    """A bundle of policies for evaluation."""
    bundle_name: str
    bundle_version: str
    policies: List[Dict[str, Any]]
    rego_files: List[str]  # Paths to Rego policy files


class OPAEngine:
    """OPA Policy Engine for evaluating Terraform resources against Rego policies."""

    def __init__(self, opa_binary_path: str = "opa"):
        """Initialize the OPA Engine.
        
        Args:
            opa_binary_path: Path to the OPA binary (default: 'opa' in PATH)
        """
        self.opa_binary_path = opa_binary_path
        self._verify_opa_installation()

    def _verify_opa_installation(self) -> bool:
        """Verify that OPA is installed and accessible.
        
        Returns:
            True if OPA is available, False otherwise
        """
        try:
            result = subprocess.run(
                [self.opa_binary_path, "version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            return False

    def evaluate_policy(self,
                       policy_path: str,
                       input_data: Dict[str, Any],
                       query: str = "data.terraform.deny") -> Dict[str, Any]:
        """Evaluate a single Rego policy against input data.
        
        Args:
            policy_path: Path to the Rego policy file
            input_data: Input data for policy evaluation
            query: OPA query to execute (default: data.terraform.deny)
            
        Returns:
            Dictionary containing evaluation results
        """
        # Create temporary file for input data
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(input_data, f, indent=2)
            input_file = f.name

        try:
            # Run OPA evaluation
            cmd = [
                self.opa_binary_path,
                "eval",
                "-d", policy_path,
                "-i", input_file,
                "--format", "json",
                query
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                return {
                    "error": True,
                    "message": f"OPA evaluation failed: {result.stderr}",
                    "result": []
                }

            # Parse OPA output
            output = json.loads(result.stdout)
            return output

        except subprocess.TimeoutExpired:
            return {
                "error": True,
                "message": "OPA evaluation timed out",
                "result": []
            }
        except json.JSONDecodeError as e:
            return {
                "error": True,
                "message": f"Failed to parse OPA output: {str(e)}",
                "result": []
            }
        finally:
            # Clean up temporary file
            if os.path.exists(input_file):
                os.unlink(input_file)

    def evaluate_resource(self,
                         resource: Any,
                         policy_bundle: PolicyBundle,
                         environment: str) -> List[PolicyEvaluation]:
        """Evaluate a single resource against a policy bundle.
        
        Args:
            resource: ParsedResource object
            policy_bundle: PolicyBundle to evaluate against
            environment: Environment name (e.g., 'PROD', 'DEV')
            
        Returns:
            List of PolicyEvaluation results
        """
        evaluations = []

        # Prepare input data for OPA
        input_data = {
            "resource": {
                "address": resource.address,
                "type": resource.resource_type,
                "provider": resource.provider,
                "mode": resource.mode,
                "values": resource.values,
                "planned_values": resource.planned_values,
                "change_action": resource.change_action
            },
            "environment": environment
        }

        # Evaluate against each policy in the bundle
        for rego_file in policy_bundle.rego_files:
            if not os.path.exists(rego_file):
                continue

            # Evaluate policy
            result = self.evaluate_policy(rego_file, input_data)

            if result.get("error"):
                evaluations.append(PolicyEvaluation(
                    policy_id="EVAL_ERROR",
                    policy_name=os.path.basename(rego_file),
                    policy_version="unknown",
                    result=PolicyResult.UNABLE_TO_EVALUATE,
                    severity=Severity.HIGH,
                    resource_address=resource.address,
                    resource_type=resource.resource_type,
                    message=result.get("message", "Policy evaluation error"),
                    details={"error": result.get("message")}
                ))
                continue

            # Process OPA results
            opa_results = result.get("result", [])
            for opa_result in opa_results:
                expressions = opa_result.get("expressions", [])
                for expr in expressions:
                    violations = expr.get("value", [])
                    if violations:
                        for violation in violations:
                            evaluations.append(self._parse_violation(violation, resource, rego_file))

        return evaluations

    def _parse_violation(self,
                        violation: Dict[str, Any],
                        resource: Any,
                        policy_file: str) -> PolicyEvaluation:
        """Parse a violation from OPA output into a PolicyEvaluation.
        
        Args:
            violation: Violation dictionary from OPA
            resource: ParsedResource object
            policy_file: Path to the policy file
            
        Returns:
            PolicyEvaluation object
        """
        # Extract violation details
        policy_id = violation.get("policy_id", "UNKNOWN")
        policy_name = violation.get("policy_name", os.path.basename(policy_file))
        policy_version = violation.get("policy_version", "1.0.0")
        message = violation.get("message", "Policy violation detected")
        severity_str = violation.get("severity", "MEDIUM")
        is_blocking = violation.get("blocking", False)
        remediation = violation.get("remediation")

        # Determine result
        if is_blocking:
            result = PolicyResult.BLOCK
        else:
            result = PolicyResult.FAIL

        # Parse severity
        try:
            severity = Severity[severity_str.upper()]
        except KeyError:
            severity = Severity.MEDIUM

        return PolicyEvaluation(
            policy_id=policy_id,
            policy_name=policy_name,
            policy_version=policy_version,
            result=result,
            severity=severity,
            resource_address=resource.address,
            resource_type=resource.resource_type,
            message=message,
            details=violation,
            remediation=remediation
        )

    def evaluate_plan(self,
                     parsed_plan: Any,
                     policy_bundle: PolicyBundle,
                     environment: str) -> List[PolicyEvaluation]:
        """Evaluate an entire Terraform plan against a policy bundle.
        
        Args:
            parsed_plan: ParsedTerraformPlan object
            policy_bundle: PolicyBundle to evaluate against
            environment: Environment name
            
        Returns:
            List of all PolicyEvaluation results
        """
        all_evaluations = []

        for resource in parsed_plan.resources:
            resource_evaluations = self.evaluate_resource(resource, policy_bundle, environment)
            all_evaluations.extend(resource_evaluations)

        return all_evaluations

    def test_policy(self, policy_path: str, test_data_path: str) -> Dict[str, Any]:
        """Test a Rego policy with test data.
        
        Args:
            policy_path: Path to the Rego policy file
            test_data_path: Path to test data JSON file
            
        Returns:
            Test results dictionary
        """
        try:
            cmd = [
                self.opa_binary_path,
                "test",
                policy_path,
                test_data_path,
                "--format", "json"
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                return json.loads(result.stdout)
            else:
                return {
                    "error": True,
                    "message": result.stderr
                }

        except Exception as e:
            return {
                "error": True,
                "message": str(e)
            }


class PolicyLoader:
    """Loads and manages policy bundles."""

    def __init__(self, policy_directory: str):
        """Initialize the Policy Loader.
        
        Args:
            policy_directory: Root directory containing policy bundles
        """
        self.policy_directory = policy_directory

    def load_bundle(self,
                   bundle_name: str,
                   cloud_provider: str,
                   environment: str) -> Optional[PolicyBundle]:
        """Load a policy bundle for a specific cloud provider and environment.
        
        Args:
            bundle_name: Name of the policy bundle
            cloud_provider: Cloud provider (AWS, AZURE, GCP)
            environment: Environment (PROD, DEV, etc.)
            
        Returns:
            PolicyBundle or None if not found
        """
        # Construct bundle path
        bundle_path = os.path.join(
            self.policy_directory,
            cloud_provider.lower(),
            environment.lower(),
            bundle_name
        )

        if not os.path.exists(bundle_path):
            # Try without environment-specific path
            bundle_path = os.path.join(
                self.policy_directory,
                cloud_provider.lower(),
                bundle_name
            )

        if not os.path.exists(bundle_path):
            return None

        # Find all Rego files in the bundle
        rego_files = []
        for root, dirs, files in os.walk(bundle_path):
            for file in files:
                if file.endswith('.rego'):
                    rego_files.append(os.path.join(root, file))

        # Load bundle metadata if available
        metadata_file = os.path.join(bundle_path, "metadata.json")
        bundle_version = "1.0.0"
        policies = []

        if os.path.exists(metadata_file):
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
                bundle_version = metadata.get("version", "1.0.0")
                policies = metadata.get("policies", [])

        return PolicyBundle(
            bundle_name=bundle_name,
            bundle_version=bundle_version,
            policies=policies,
            rego_files=rego_files
        )

    def list_available_bundles(self, cloud_provider: str) -> List[str]:
        """List all available policy bundles for a cloud provider.
        
        Args:
            cloud_provider: Cloud provider name
            
        Returns:
            List of bundle names
        """
        provider_path = os.path.join(self.policy_directory, cloud_provider.lower())
        if not os.path.exists(provider_path):
            return []

        bundles = []
        for item in os.listdir(provider_path):
            item_path = os.path.join(provider_path, item)
            if os.path.isdir(item_path):
                bundles.append(item)

        return bundles
