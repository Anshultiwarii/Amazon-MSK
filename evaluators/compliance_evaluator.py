"""Compliance Evaluator - Main evaluation orchestrator.

This module orchestrates the complete compliance evaluation workflow,
from parsing Terraform plans to generating compliance certificates.
"""

import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parsers.terraform_plan_parser import TerraformPlanParser, ParsedTerraformPlan, ValidationStatus
from parsers.cloud_identifier import CloudIdentifier, CloudProvider, IdentificationResult
from evaluators.opa_engine import OPAEngine, PolicyBundle, PolicyEvaluation
from certificate.compliance_certificate import (
    ComplianceCertificateGenerator,
    ComplianceCertificate,
    ComplianceStatus
)


@dataclass
class EvaluationContext:
    """Context for compliance evaluation."""
    environment: str
    policy_bundle_name: str
    policy_directory: str
    opa_binary_path: str = "opa"


@dataclass
class EvaluationResult:
    """Complete result of compliance evaluation."""
    success: bool
    certificate: Optional[ComplianceCertificate]
    errors: List[str]
    warnings: List[str]
    evaluation_time_seconds: float


class ComplianceEvaluator:
    """Main orchestrator for compliance evaluation."""

    def __init__(self, context: EvaluationContext):
        """Initialize the compliance evaluator.
        
        Args:
            context: EvaluationContext with configuration
        """
        self.context = context
        self.parser = TerraformPlanParser()
        self.identifier = CloudIdentifier()
        self.opa_engine = OPAEngine(opa_binary_path=context.opa_binary_path)
        self.cert_generator = ComplianceCertificateGenerator()
        
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def evaluate_plan_file(self, plan_file_path: str) -> EvaluationResult:
        """Evaluate a Terraform plan file and generate compliance certificate.
        
        Args:
            plan_file_path: Path to Terraform plan JSON file
            
        Returns:
            EvaluationResult containing certificate or errors
        """
        start_time = time.time()
        
        try:
            # Step 1: Parse Terraform plan
            parsed_plan, validation_result = self._parse_plan(plan_file_path)
            if not parsed_plan:
                return self._create_error_result(
                    f"Failed to parse Terraform plan: {validation_result.message}",
                    time.time() - start_time
                )
            
            # Step 2: Identify cloud provider and services
            identification_result = self._identify_cloud_resources(parsed_plan)
            if identification_result.primary_provider == CloudProvider.UNKNOWN:
                self.warnings.append("Unable to identify primary cloud provider")
            
            # Step 3: Load appropriate policy bundle
            policy_bundle = self._load_policy_bundle(identification_result)
            if not policy_bundle:
                return self._create_error_result(
                    f"Failed to load policy bundle for {identification_result.primary_provider.value}",
                    time.time() - start_time
                )
            
            # Step 4: Evaluate policies
            evaluations = self._evaluate_policies(
                parsed_plan,
                policy_bundle,
                identification_result
            )
            
            # Step 5: Generate compliance certificate
            certificate = self._generate_certificate(
                evaluations,
                parsed_plan,
                identification_result,
                policy_bundle,
                time.time() - start_time
            )
            
            return EvaluationResult(
                success=True,
                certificate=certificate,
                errors=self.errors,
                warnings=self.warnings,
                evaluation_time_seconds=time.time() - start_time
            )
            
        except Exception as e:
            return self._create_error_result(
                f"Unexpected error during evaluation: {str(e)}",
                time.time() - start_time
            )

    def _parse_plan(self, plan_file_path: str) -> Tuple[Optional[ParsedTerraformPlan], Any]:
        """Parse Terraform plan file."""
        parsed_plan, validation_result = self.parser.parse_plan_file(plan_file_path)
        
        if validation_result.status == ValidationStatus.INVALID:
            self.errors.append(validation_result.message)
            return None, validation_result
        
        if validation_result.status == ValidationStatus.INSUFFICIENT_DATA:
            self.errors.append(validation_result.message)
            self.errors.extend([
                f"Missing field: {field}" for field in validation_result.missing_fields
            ])
            return None, validation_result
        
        # Add warnings from validation
        self.warnings.extend(validation_result.warnings)
        
        return parsed_plan, validation_result

    def _identify_cloud_resources(self, parsed_plan: ParsedTerraformPlan) -> IdentificationResult:
        """Identify cloud providers and services from parsed plan."""
        identification_result = self.identifier.identify_from_plan(parsed_plan)
        
        # Log identification results
        if identification_result.primary_provider != CloudProvider.UNKNOWN:
            print(f"Identified primary cloud provider: {identification_result.primary_provider.value}")
        
        if identification_result.services:
            print(f"Identified {len(identification_result.services)} cloud services")
            for service in identification_result.services:
                print(f"  - {service.service_name} ({service.service_category})")
        
        return identification_result

    def _load_policy_bundle(self, identification_result: IdentificationResult) -> Optional[PolicyBundle]:
        """Load appropriate policy bundle based on cloud provider and environment."""
        from evaluators.opa_engine import PolicyLoader
        
        loader = PolicyLoader(self.context.policy_directory)
        
        # Try to load environment-specific bundle
        bundle = loader.load_bundle(
            self.context.policy_bundle_name,
            identification_result.primary_provider.value,
            self.context.environment
        )
        
        if not bundle:
            self.errors.append(
                f"Policy bundle '{self.context.policy_bundle_name}' not found for "
                f"{identification_result.primary_provider.value}/{self.context.environment}"
            )
            return None
        
        print(f"Loaded policy bundle: {bundle.bundle_name} v{bundle.bundle_version}")
        print(f"  Policies: {len(bundle.rego_files)} Rego files")
        
        return bundle

    def _evaluate_policies(
        self,
        parsed_plan: ParsedTerraformPlan,
        policy_bundle: PolicyBundle,
        identification_result: IdentificationResult
    ) -> List[PolicyEvaluation]:
        """Evaluate all policies against the Terraform plan."""
        print(f"\nEvaluating {len(parsed_plan.resources)} resources against policies...")
        
        evaluations = self.opa_engine.evaluate_plan(
            parsed_plan,
            policy_bundle,
            self.context.environment
        )
        
        # Count results
        pass_count = sum(1 for e in evaluations if e.result.value == "PASS")
        fail_count = sum(1 for e in evaluations if e.result.value == "FAIL")
        block_count = sum(1 for e in evaluations if e.result.value == "BLOCK")
        
        print(f"\nPolicy Evaluation Results:")
        print(f"  Total Evaluations: {len(evaluations)}")
        print(f"  Passed: {pass_count}")
        print(f"  Failed: {fail_count}")
        print(f"  Blocked: {block_count}")
        
        return evaluations

    def _generate_certificate(
        self,
        evaluations: List[PolicyEvaluation],
        parsed_plan: ParsedTerraformPlan,
        identification_result: IdentificationResult,
        policy_bundle: PolicyBundle,
        evaluation_duration: float
    ) -> ComplianceCertificate:
        """Generate compliance certificate from evaluation results."""
        certificate = self.cert_generator.generate_certificate(
            evaluations=evaluations,
            parsed_plan=parsed_plan,
            identification_result=identification_result,
            environment=self.context.environment,
            policy_bundle_name=policy_bundle.bundle_name,
            policy_bundle_version=policy_bundle.bundle_version,
            evaluation_duration=evaluation_duration
        )
        
        print(f"\n{'='*60}")
        print(f"COMPLIANCE CERTIFICATE GENERATED")
        print(f"{'='*60}")
        print(f"Certificate ID: {certificate.certificate_id}")
        print(f"Overall Status: {certificate.overall_status.value}")
        print(f"Hard-Mandate Status: {certificate.hard_mandate_status.value}")
        print(f"Production Release Approved: {certificate.production_release_approved}")
        print(f"Human Review Required: {certificate.human_review_required}")
        print(f"\nViolations: {len(certificate.violations)}")
        
        if certificate.violations:
            print(f"\nViolation Summary:")
            for violation in certificate.violations:
                print(f"  [{violation.severity}] {violation.policy_name}")
                print(f"    Resource: {violation.resource_address}")
                print(f"    Reason: {violation.reason}")
                if violation.remediation:
                    print(f"    Remediation: {violation.remediation}")
                print()
        
        print(f"{'='*60}")
        
        return certificate

    def _create_error_result(self, error_message: str, elapsed_time: float) -> EvaluationResult:
        """Create an error result."""
        self.errors.append(error_message)
        return EvaluationResult(
            success=False,
            certificate=None,
            errors=self.errors,
            warnings=self.warnings,
            evaluation_time_seconds=elapsed_time
        )


class DifferentialComplianceAnalyzer:
    """Analyzes differences between two compliance evaluations."""

    def __init__(self):
        """Initialize the differential analyzer."""
        pass

    def compare_certificates(
        self,
        previous_cert: ComplianceCertificate,
        current_cert: ComplianceCertificate
    ) -> Dict[str, Any]:
        """Compare two compliance certificates and identify changes.
        
        Args:
            previous_cert: Previous compliance certificate
            current_cert: Current compliance certificate
            
        Returns:
            Dictionary containing comparison results
        """
        # Extract violation IDs
        prev_violations = {v.policy_id + ":" + v.resource_address for v in previous_cert.violations}
        curr_violations = {v.policy_id + ":" + v.resource_address for v in current_cert.violations}
        
        # Find new, resolved, and persistent violations
        new_violations = curr_violations - prev_violations
        resolved_violations = prev_violations - curr_violations
        persistent_violations = prev_violations & curr_violations
        
        # Get detailed violation objects
        new_violation_details = [
            v for v in current_cert.violations
            if (v.policy_id + ":" + v.resource_address) in new_violations
        ]
        
        resolved_violation_details = [
            v for v in previous_cert.violations
            if (v.policy_id + ":" + v.resource_address) in resolved_violations
        ]
        
        # Status change
        status_changed = previous_cert.overall_status != current_cert.overall_status
        
        return {
            "status_changed": status_changed,
            "previous_status": previous_cert.overall_status.value,
            "current_status": current_cert.overall_status.value,
            "new_violations_count": len(new_violations),
            "resolved_violations_count": len(resolved_violations),
            "persistent_violations_count": len(persistent_violations),
            "new_violations": new_violation_details,
            "resolved_violations": resolved_violation_details,
            "improvement": len(resolved_violations) > len(new_violations),
            "regression": len(new_violations) > len(resolved_violations)
        }

    def generate_diff_report(self, comparison: Dict[str, Any]) -> str:
        """Generate a human-readable diff report.
        
        Args:
            comparison: Comparison result from compare_certificates
            
        Returns:
            Formatted diff report string
        """
        lines = []
        lines.append("="*60)
        lines.append("COMPLIANCE DIFFERENTIAL ANALYSIS")
        lines.append("="*60)
        lines.append("")
        
        # Status change
        if comparison["status_changed"]:
            lines.append(f"Status Changed: {comparison['previous_status']} → {comparison['current_status']}")
        else:
            lines.append(f"Status: {comparison['current_status']} (unchanged)")
        lines.append("")
        
        # Summary
        lines.append("Violation Changes:")
        lines.append(f"  New Violations: {comparison['new_violations_count']}")
        lines.append(f"  Resolved Violations: {comparison['resolved_violations_count']}")
        lines.append(f"  Persistent Violations: {comparison['persistent_violations_count']}")
        lines.append("")
        
        # Trend
        if comparison["improvement"]:
            lines.append("✓ Trend: IMPROVEMENT")
        elif comparison["regression"]:
            lines.append("✗ Trend: REGRESSION")
        else:
            lines.append("→ Trend: NO CHANGE")
        lines.append("")
        
        # New violations
        if comparison["new_violations"]:
            lines.append("New Violations:")
            for v in comparison["new_violations"]:
                lines.append(f"  [{v.severity}] {v.policy_name}")
                lines.append(f"    Resource: {v.resource_address}")
                lines.append(f"    Reason: {v.reason}")
                lines.append("")
        
        # Resolved violations
        if comparison["resolved_violations"]:
            lines.append("Resolved Violations:")
            for v in comparison["resolved_violations"]:
                lines.append(f"  [{v.severity}] {v.policy_name}")
                lines.append(f"    Resource: {v.resource_address}")
                lines.append("")
        
        lines.append("="*60)
        
        return "\n".join(lines)
