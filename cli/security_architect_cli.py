#!/usr/bin/env python3
"""Security Architect Agent CLI.

Command-line interface for the Security Architect Agent that evaluates
Terraform plans against banking security hard-mandates and generates
Compliance Certificates.
"""

import argparse
import sys
import os
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evaluators.compliance_evaluator import (
    ComplianceEvaluator,
    EvaluationContext,
    DifferentialComplianceAnalyzer
)
from certificate.compliance_certificate import ComplianceCertificateGenerator
from utils.remediation_guide import RemediationGuideProvider


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Security Architect Agent - Compliance Guardrail Enforcement",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Evaluate a Terraform plan for production
  %(prog)s evaluate --plan tfplan.json --environment PROD --output certificate.json

  # Compare two compliance certificates
  %(prog)s diff --previous cert1.json --current cert2.json

  # Get remediation guidance for a policy
  %(prog)s remediate --policy SEC-GCP-GKE-001

  # List all available policies
  %(prog)s list-policies --provider GCP
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Evaluate command
    evaluate_parser = subparsers.add_parser(
        "evaluate",
        help="Evaluate a Terraform plan against security policies"
    )
    evaluate_parser.add_argument(
        "--plan",
        required=True,
        help="Path to Terraform plan JSON file"
    )
    evaluate_parser.add_argument(
        "--environment",
        required=True,
        choices=["DEV", "TEST", "UAT", "PRE", "PROD", "DR"],
        help="Target environment"
    )
    evaluate_parser.add_argument(
        "--policy-dir",
        default="./src/policies",
        help="Directory containing policy bundles (default: ./src/policies)"
    )
    evaluate_parser.add_argument(
        "--policy-bundle",
        default="banking-hard-mandates",
        help="Policy bundle name (default: banking-hard-mandates)"
    )
    evaluate_parser.add_argument(
        "--output",
        help="Output file for compliance certificate (JSON)"
    )
    evaluate_parser.add_argument(
        "--opa-binary",
        default="opa",
        help="Path to OPA binary (default: opa)"
    )
    evaluate_parser.add_argument(
        "--fail-on-block",
        action="store_true",
        help="Exit with non-zero status if blocking violations are found"
    )

    # Diff command
    diff_parser = subparsers.add_parser(
        "diff",
        help="Compare two compliance certificates"
    )
    diff_parser.add_argument(
        "--previous",
        required=True,
        help="Path to previous compliance certificate JSON"
    )
    diff_parser.add_argument(
        "--current",
        required=True,
        help="Path to current compliance certificate JSON"
    )
    diff_parser.add_argument(
        "--output",
        help="Output file for diff report"
    )

    # Remediate command
    remediate_parser = subparsers.add_parser(
        "remediate",
        help="Get remediation guidance for a policy"
    )
    remediate_parser.add_argument(
        "--policy",
        required=True,
        help="Policy ID (e.g., SEC-GCP-GKE-001)"
    )

    # List policies command
    list_parser = subparsers.add_parser(
        "list-policies",
        help="List available policies"
    )
    list_parser.add_argument(
        "--provider",
        choices=["AWS", "AZURE", "GCP", "ALL"],
        default="ALL",
        help="Filter by cloud provider"
    )

    # Validate command
    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate a Terraform plan JSON structure"
    )
    validate_parser.add_argument(
        "--plan",
        required=True,
        help="Path to Terraform plan JSON file"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Execute command
    if args.command == "evaluate":
        return cmd_evaluate(args)
    elif args.command == "diff":
        return cmd_diff(args)
    elif args.command == "remediate":
        return cmd_remediate(args)
    elif args.command == "list-policies":
        return cmd_list_policies(args)
    elif args.command == "validate":
        return cmd_validate(args)
    else:
        parser.print_help()
        return 1


def cmd_evaluate(args):
    """Execute the evaluate command."""
    print("="*70)
    print("Security Architect Agent - Compliance Evaluation")
    print("="*70)
    print(f"Plan: {args.plan}")
    print(f"Environment: {args.environment}")
    print(f"Policy Bundle: {args.policy_bundle}")
    print("="*70)
    print()

    # Check if plan file exists
    if not os.path.exists(args.plan):
        print(f"ERROR: Plan file not found: {args.plan}")
        return 1

    # Create evaluation context
    context = EvaluationContext(
        environment=args.environment,
        policy_bundle_name=args.policy_bundle,
        policy_directory=args.policy_dir,
        opa_binary_path=args.opa_binary
    )

    # Create evaluator
    evaluator = ComplianceEvaluator(context)

    # Evaluate plan
    result = evaluator.evaluate_plan_file(args.plan)

    # Print errors and warnings
    if result.errors:
        print("\nERRORS:")
        for error in result.errors:
            print(f"  - {error}")

    if result.warnings:
        print("\nWARNINGS:")
        for warning in result.warnings:
            print(f"  - {warning}")

    # Handle evaluation failure
    if not result.success:
        print("\nEvaluation FAILED")
        return 1

    # Export certificate
    if args.output:
        cert_generator = ComplianceCertificateGenerator()
        cert_generator.export_to_file(result.certificate, args.output)
        print(f"\nCompliance certificate saved to: {args.output}")
    else:
        # Print certificate to stdout
        cert_generator = ComplianceCertificateGenerator()
        cert_json = cert_generator.export_to_json(result.certificate)
        print("\nCompliance Certificate:")
        print(cert_json)

    # Exit with appropriate status
    if args.fail_on_block and result.certificate.overall_status.value == "BLOCK":
        print("\nEXITING WITH FAILURE: Blocking violations detected")
        return 1

    return 0


def cmd_diff(args):
    """Execute the diff command."""
    print("="*70)
    print("Compliance Certificate Differential Analysis")
    print("="*70)
    print()

    # Load certificates
    try:
        with open(args.previous, 'r') as f:
            prev_data = json.load(f)
        with open(args.current, 'r') as f:
            curr_data = json.load(f)
    except FileNotFoundError as e:
        print(f"ERROR: Certificate file not found: {e.filename}")
        return 1
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in certificate file: {str(e)}")
        return 1

    # Note: For a complete implementation, we would need to deserialize
    # the JSON back into ComplianceCertificate objects. For now, we'll
    # work with the JSON data directly.

    print(f"Previous Certificate: {args.previous}")
    print(f"  Status: {prev_data.get('overall_status')}")
    print(f"  Violations: {len(prev_data.get('violations', []))}")
    print()
    print(f"Current Certificate: {args.current}")
    print(f"  Status: {curr_data.get('overall_status')}")
    print(f"  Violations: {len(curr_data.get('violations', []))}")
    print()

    # Simple comparison
    prev_count = len(prev_data.get('violations', []))
    curr_count = len(curr_data.get('violations', []))

    if curr_count < prev_count:
        print("✓ IMPROVEMENT: Fewer violations detected")
    elif curr_count > prev_count:
        print("✗ REGRESSION: More violations detected")
    else:
        print("→ NO CHANGE: Same number of violations")

    return 0


def cmd_remediate(args):
    """Execute the remediate command."""
    guide_provider = RemediationGuideProvider()
    guidance = guide_provider.get_guidance(args.policy)

    if not guidance:
        print(f"ERROR: No remediation guidance found for policy: {args.policy}")
        print(f"\nAvailable policies:")
        for policy_id in guide_provider.list_all_policies():
            print(f"  - {policy_id}")
        return 1

    # Print formatted guidance
    print(guide_provider.format_guidance(guidance))
    return 0


def cmd_list_policies(args):
    """Execute the list-policies command."""
    guide_provider = RemediationGuideProvider()

    print("="*70)
    print("Available Security Policies")
    print("="*70)
    print()

    if args.provider == "ALL":
        for provider in ["AWS", "AZURE", "GCP"]:
            policies = guide_provider.get_guidance_by_provider(provider)
            if policies:
                print(f"{provider}:")
                for policy in policies:
                    print(f"  {policy.policy_id}: {policy.violation_description}")
                print()
    else:
        policies = guide_provider.get_guidance_by_provider(args.provider)
        if policies:
            print(f"{args.provider}:")
            for policy in policies:
                print(f"  {policy.policy_id}: {policy.violation_description}")
        else:
            print(f"No policies found for provider: {args.provider}")

    return 0


def cmd_validate(args):
    """Execute the validate command."""
    from parsers.terraform_plan_parser import TerraformPlanParser

    print("="*70)
    print("Terraform Plan Validation")
    print("="*70)
    print(f"Plan: {args.plan}")
    print()

    parser = TerraformPlanParser()
    parsed_plan, validation_result = parser.parse_plan_file(args.plan)

    print(f"Validation Status: {validation_result.status.value}")
    print(f"Message: {validation_result.message}")

    if validation_result.missing_fields:
        print(f"\nMissing Fields:")
        for field in validation_result.missing_fields:
            print(f"  - {field}")

    if validation_result.warnings:
        print(f"\nWarnings:")
        for warning in validation_result.warnings:
            print(f"  - {warning}")

    if parsed_plan:
        print(f"\nPlan Summary:")
        print(f"  Terraform Version: {parsed_plan.terraform_version}")
        print(f"  Resources: {len(parsed_plan.resources)}")
        print(f"  Providers: {len(parsed_plan.provider_configs)}")

    return 0 if parsed_plan else 1


if __name__ == "__main__":
    sys.exit(main())
