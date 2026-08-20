"""Compliance Certificate Generator.

This module generates ComplianceCertificate artifacts that serve as
mandatory security gates for production releases.
"""

import json
import hashlib
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import uuid


class ComplianceStatus(Enum):
    """Overall compliance status."""
    PASS = "PASS"
    FAIL = "FAIL"
    BLOCK = "BLOCK"
    UNABLE_TO_EVALUATE = "UNABLE_TO_EVALUATE"


class HardMandateStatus(Enum):
    """Hard-mandate specific status."""
    ALL_PASSED = "ALL_PASSED"
    VIOLATIONS_DETECTED = "VIOLATIONS_DETECTED"
    BLOCKING_VIOLATIONS = "BLOCKING_VIOLATIONS"


@dataclass
class ViolationRecord:
    """Record of a single policy violation."""
    violation_id: str
    policy_id: str
    policy_name: str
    policy_version: str
    cloud_provider: str
    cloud_service: Optional[str]
    resource_address: str
    resource_type: str
    attribute: str
    severity: str
    status: str  # FAIL or BLOCK
    reason: str
    remediation: Optional[str]
    current_value: Any
    required_value: Any


@dataclass
class PolicySummary:
    """Summary of policy evaluation results."""
    total_policies_evaluated: int
    passed_policies: int
    failed_policies: int
    blocked_policies: int
    not_applicable_policies: int
    unable_to_evaluate_policies: int


@dataclass
class ResourceSummary:
    """Summary of evaluated resources."""
    total_resources: int
    compliant_resources: int
    non_compliant_resources: int
    resources_with_blocking_violations: int
    resources_by_provider: Dict[str, int]
    resources_by_service: Dict[str, int]


@dataclass
class AuditMetadata:
    """Audit and traceability metadata."""
    evaluation_timestamp: str
    evaluator: str
    plan_hash: Optional[str]
    policy_engine: str
    policy_engine_version: str
    terraform_version: Optional[str]
    evaluation_duration_seconds: Optional[float]


@dataclass
class ComplianceCertificate:
    """Compliance Certificate - Mandatory for production release."""
    
    # Certificate identification
    certificate_id: str
    certificate_version: str
    
    # Compliance decision
    overall_status: ComplianceStatus
    hard_mandate_status: HardMandateStatus
    production_release_approved: bool
    human_review_required: bool
    
    # Context
    cloud_provider: str
    cloud_service: Optional[str]
    environment: str
    
    # Policy information
    policy_bundle: str
    policy_bundle_version: str
    
    # Evaluation results
    violations: List[ViolationRecord]
    policy_summary: PolicySummary
    resource_summary: ResourceSummary
    
    # Audit trail
    audit_metadata: AuditMetadata
    
    # Additional context
    notes: Optional[str] = None
    approval_required_from: Optional[List[str]] = None


class ComplianceCertificateGenerator:
    """Generates ComplianceCertificate from policy evaluation results."""

    def __init__(self):
        """Initialize the certificate generator."""
        self.certificate_version = "1.0.0"

    def generate_certificate(
        self,
        evaluations: List[Any],  # List of PolicyEvaluation objects
        parsed_plan: Any,  # ParsedTerraformPlan
        identification_result: Any,  # IdentificationResult
        environment: str,
        policy_bundle_name: str,
        policy_bundle_version: str,
        policy_engine: str = "OPA",
        policy_engine_version: str = "0.50.0",
        evaluation_duration: Optional[float] = None
    ) -> ComplianceCertificate:
        """Generate a compliance certificate from evaluation results.
        
        Args:
            evaluations: List of PolicyEvaluation objects
            parsed_plan: ParsedTerraformPlan object
            identification_result: IdentificationResult object
            environment: Environment name (e.g., 'PROD', 'DEV')
            policy_bundle_name: Name of the policy bundle used
            policy_bundle_version: Version of the policy bundle
            policy_engine: Policy engine name (default: 'OPA')
            policy_engine_version: Policy engine version
            evaluation_duration: Duration of evaluation in seconds
            
        Returns:
            ComplianceCertificate object
        """
        # Generate certificate ID
        certificate_id = str(uuid.uuid4())
        
        # Calculate plan hash for traceability
        plan_hash = self._calculate_plan_hash(parsed_plan.raw_plan)
        
        # Process violations
        violations = self._process_violations(evaluations, identification_result)
        
        # Generate policy summary
        policy_summary = self._generate_policy_summary(evaluations)
        
        # Generate resource summary
        resource_summary = self._generate_resource_summary(
            parsed_plan,
            evaluations,
            identification_result
        )
        
        # Determine compliance status
        overall_status = self._determine_overall_status(evaluations)
        hard_mandate_status = self._determine_hard_mandate_status(evaluations)
        
        # Determine production release approval
        production_release_approved = self._determine_production_approval(
            overall_status,
            hard_mandate_status,
            environment
        )
        
        # Determine if human review is required
        human_review_required = self._determine_human_review_required(
            overall_status,
            hard_mandate_status,
            environment
        )
        
        # Create audit metadata
        audit_metadata = AuditMetadata(
            evaluation_timestamp=datetime.utcnow().isoformat() + "Z",
            evaluator="Security_Architect_Agent",
            plan_hash=plan_hash,
            policy_engine=policy_engine,
            policy_engine_version=policy_engine_version,
            terraform_version=parsed_plan.terraform_version,
            evaluation_duration_seconds=evaluation_duration
        )
        
        # Determine primary cloud provider and service
        cloud_provider = identification_result.primary_provider.value
        cloud_service = None
        if identification_result.services:
            cloud_service = identification_result.services[0].service_name
        
        # Generate approval requirements
        approval_required_from = self._determine_approval_requirements(
            overall_status,
            hard_mandate_status,
            environment
        )
        
        return ComplianceCertificate(
            certificate_id=certificate_id,
            certificate_version=self.certificate_version,
            overall_status=overall_status,
            hard_mandate_status=hard_mandate_status,
            production_release_approved=production_release_approved,
            human_review_required=human_review_required,
            cloud_provider=cloud_provider,
            cloud_service=cloud_service,
            environment=environment,
            policy_bundle=policy_bundle_name,
            policy_bundle_version=policy_bundle_version,
            violations=violations,
            policy_summary=policy_summary,
            resource_summary=resource_summary,
            audit_metadata=audit_metadata,
            approval_required_from=approval_required_from
        )

    def _calculate_plan_hash(self, raw_plan: Dict[str, Any]) -> str:
        """Calculate a hash of the Terraform plan for traceability."""
        plan_json = json.dumps(raw_plan, sort_keys=True)
        return hashlib.sha256(plan_json.encode()).hexdigest()

    def _process_violations(
        self,
        evaluations: List[Any],
        identification_result: Any
    ) -> List[ViolationRecord]:
        """Process policy evaluations into violation records."""
        violations = []
        
        for evaluation in evaluations:
            # Only include failures and blocks
            if evaluation.result.value in ["FAIL", "BLOCK"]:
                # Determine cloud service
                cloud_service = None
                for service in identification_result.services:
                    if evaluation.resource_type in service.resource_types:
                        cloud_service = service.service_name
                        break
                
                # Extract values from details
                current_value = evaluation.details.get("current_value", "unknown")
                required_value = evaluation.details.get("required_value", "unknown")
                attribute = evaluation.details.get("attribute", "unknown")
                
                violation = ViolationRecord(
                    violation_id=str(uuid.uuid4()),
                    policy_id=evaluation.policy_id,
                    policy_name=evaluation.policy_name,
                    policy_version=evaluation.policy_version,
                    cloud_provider=identification_result.primary_provider.value,
                    cloud_service=cloud_service,
                    resource_address=evaluation.resource_address,
                    resource_type=evaluation.resource_type,
                    attribute=attribute,
                    severity=evaluation.severity.value,
                    status=evaluation.result.value,
                    reason=evaluation.message,
                    remediation=evaluation.remediation,
                    current_value=current_value,
                    required_value=required_value
                )
                violations.append(violation)
        
        return violations

    def _generate_policy_summary(self, evaluations: List[Any]) -> PolicySummary:
        """Generate summary of policy evaluation results."""
        total = len(evaluations)
        passed = sum(1 for e in evaluations if e.result.value == "PASS")
        failed = sum(1 for e in evaluations if e.result.value == "FAIL")
        blocked = sum(1 for e in evaluations if e.result.value == "BLOCK")
        not_applicable = sum(1 for e in evaluations if e.result.value == "NOT_APPLICABLE")
        unable = sum(1 for e in evaluations if e.result.value == "UNABLE_TO_EVALUATE")
        
        return PolicySummary(
            total_policies_evaluated=total,
            passed_policies=passed,
            failed_policies=failed,
            blocked_policies=blocked,
            not_applicable_policies=not_applicable,
            unable_to_evaluate_policies=unable
        )

    def _generate_resource_summary(
        self,
        parsed_plan: Any,
        evaluations: List[Any],
        identification_result: Any
    ) -> ResourceSummary:
        """Generate summary of evaluated resources."""
        total_resources = len(parsed_plan.resources)
        
        # Find resources with violations
        resources_with_violations = set()
        resources_with_blocking = set()
        
        for evaluation in evaluations:
            if evaluation.result.value in ["FAIL", "BLOCK"]:
                resources_with_violations.add(evaluation.resource_address)
                if evaluation.result.value == "BLOCK":
                    resources_with_blocking.add(evaluation.resource_address)
        
        compliant = total_resources - len(resources_with_violations)
        non_compliant = len(resources_with_violations)
        blocking = len(resources_with_blocking)
        
        # Resources by provider
        resources_by_provider = {}
        for provider, count in identification_result.resource_count_by_provider.items():
            resources_by_provider[provider.value] = count
        
        # Resources by service
        resources_by_service = {}
        for service in identification_result.services:
            count = sum(1 for r in parsed_plan.resources if r.resource_type in service.resource_types)
            resources_by_service[service.service_name] = count
        
        return ResourceSummary(
            total_resources=total_resources,
            compliant_resources=compliant,
            non_compliant_resources=non_compliant,
            resources_with_blocking_violations=blocking,
            resources_by_provider=resources_by_provider,
            resources_by_service=resources_by_service
        )

    def _determine_overall_status(self, evaluations: List[Any]) -> ComplianceStatus:
        """Determine overall compliance status."""
        # Check for blocking violations
        has_block = any(e.result.value == "BLOCK" for e in evaluations)
        if has_block:
            return ComplianceStatus.BLOCK
        
        # Check for failures
        has_fail = any(e.result.value == "FAIL" for e in evaluations)
        if has_fail:
            return ComplianceStatus.FAIL
        
        # Check if unable to evaluate
        has_unable = any(e.result.value == "UNABLE_TO_EVALUATE" for e in evaluations)
        if has_unable:
            return ComplianceStatus.UNABLE_TO_EVALUATE
        
        return ComplianceStatus.PASS

    def _determine_hard_mandate_status(self, evaluations: List[Any]) -> HardMandateStatus:
        """Determine hard-mandate specific status."""
        # Check for blocking violations (hard-mandate failures)
        has_blocking = any(e.result.value == "BLOCK" for e in evaluations)
        if has_blocking:
            return HardMandateStatus.BLOCKING_VIOLATIONS
        
        # Check for any violations
        has_violations = any(e.result.value in ["FAIL", "BLOCK"] for e in evaluations)
        if has_violations:
            return HardMandateStatus.VIOLATIONS_DETECTED
        
        return HardMandateStatus.ALL_PASSED

    def _determine_production_approval(
        self,
        overall_status: ComplianceStatus,
        hard_mandate_status: HardMandateStatus,
        environment: str
    ) -> bool:
        """Determine if production release is approved based on compliance status."""
        # For production, blocking violations prevent approval
        if environment.upper() == "PROD":
            if overall_status == ComplianceStatus.BLOCK:
                return False
            if hard_mandate_status == HardMandateStatus.BLOCKING_VIOLATIONS:
                return False
            if overall_status == ComplianceStatus.UNABLE_TO_EVALUATE:
                return False
        
        # PASS allows approval
        if overall_status == ComplianceStatus.PASS:
            return True
        
        # FAIL requires human decision
        return False

    def _determine_human_review_required(
        self,
        overall_status: ComplianceStatus,
        hard_mandate_status: HardMandateStatus,
        environment: str
    ) -> bool:
        """Determine if human review is required."""
        # Always require review for blocking violations
        if overall_status == ComplianceStatus.BLOCK:
            return True
        
        # Require review for production failures
        if environment.upper() == "PROD" and overall_status == ComplianceStatus.FAIL:
            return True
        
        # Require review if unable to evaluate
        if overall_status == ComplianceStatus.UNABLE_TO_EVALUATE:
            return True
        
        return False

    def _determine_approval_requirements(
        self,
        overall_status: ComplianceStatus,
        hard_mandate_status: HardMandateStatus,
        environment: str
    ) -> Optional[List[str]]:
        """Determine who needs to approve based on compliance status."""
        approvers = []
        
        if overall_status == ComplianceStatus.BLOCK:
            approvers.extend(["Security Team", "CISO"])
        
        if environment.upper() == "PROD" and overall_status == ComplianceStatus.FAIL:
            approvers.extend(["Security Team", "Change Manager"])
        
        if overall_status == ComplianceStatus.UNABLE_TO_EVALUATE:
            approvers.append("Security Team")
        
        return approvers if approvers else None

    def export_to_json(self, certificate: ComplianceCertificate) -> str:
        """Export certificate to JSON format."""
        # Convert to dictionary
        cert_dict = self._certificate_to_dict(certificate)
        return json.dumps(cert_dict, indent=2)

    def export_to_file(self, certificate: ComplianceCertificate, file_path: str):
        """Export certificate to a JSON file."""
        cert_json = self.export_to_json(certificate)
        with open(file_path, 'w') as f:
            f.write(cert_json)

    def _certificate_to_dict(self, certificate: ComplianceCertificate) -> Dict[str, Any]:
        """Convert certificate to dictionary with proper enum handling."""
        cert_dict = asdict(certificate)
        
        # Convert enums to values
        cert_dict['overall_status'] = certificate.overall_status.value
        cert_dict['hard_mandate_status'] = certificate.hard_mandate_status.value
        
        return cert_dict
