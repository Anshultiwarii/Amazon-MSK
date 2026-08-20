# Review Agent - Static Code Analysis & Quality Assurance

## Overview

The **Review Agent** is the ADLC (Automated Development Lifecycle) Static Code Analysis and Quality Assurance agent for Terraform implementations across AWS, Azure, and GCP.

It performs comprehensive static analysis to enforce:
- Platform Engineering Standards
- Cost-Center Metadata Policy
- Security best practices
- Naming conventions
- Documentation requirements

## Features

### 1. Cloud Provider Detection
- Automatically detects cloud provider (AWS, Azure, GCP)
- Identifies cloud services being deployed
- Applies provider-specific validation rules

### 2. Static Analysis Tools Integration
- **TFLint**: Terraform linting and best practices
- **TFSec**: Security scanning for Terraform
- **Terraform Validate**: Syntax and configuration validation

### 3. Security Scanning
- **Secret Detection**: Identifies hardcoded secrets, API keys, passwords, tokens
- **Insecure Defaults**: Detects insecure configurations (public access, disabled encryption, etc.)
- **Security Misconfigurations**: Identifies security policy violations

### 4. Policy Validation

#### Naming Conventions
- Terraform identifiers: `lowercase_with_underscores`
- Cloud resource names: Provider-specific patterns
- Environment identifiers
- Required prefixes/suffixes

#### Metadata/Tagging (Cost-Center Policy)
- **AWS**: Validates required tags on resources
- **Azure**: Validates required tags on resources
- **GCP**: Validates required labels on resources

Default required metadata:
- `cost_center`
- `business_unit`
- `environment`
- `owner`
- `application`
- `project`

#### Documentation
- Variable descriptions (required, meaningful, minimum length)
- Output descriptions (required, meaningful, minimum length)
- Module README.md
- Inline resource documentation

### 5. Severity Classification

- **CRITICAL**: Hardcoded secrets, critical security misconfigurations
- **HIGH**: Missing encryption, missing security controls, missing required metadata
- **MEDIUM**: Naming violations, missing documentation, deprecated patterns
- **LOW**: Minor code quality issues
- **INFO**: Advisory recommendations

### 6. Gating Mechanism

The Review Agent produces a **ReviewAuditLog** with a gate status:

- **PASS**: All blocking issues resolved
- **FAIL**: Blocking issues present (CRITICAL or HIGH by default)
- **ADVISORY**: Informational mode, no blocking

## Installation

### Prerequisites

Optional (for enhanced scanning):
```bash
# Install TFLint
curl -s https://raw.githubusercontent.com/terraform-linters/tflint/master/install_linux.sh | bash

# Install TFSec
curl -s https://raw.githubusercontent.com/aquasecurity/tfsec/master/scripts/install_linux.sh | bash

# Install Terraform
# Follow official Terraform installation guide
```

### Python Package

```bash
pip install -r requirements.txt
```

## Usage

### Command Line

```bash
# Basic usage
python -m review_agent.review_agent /path/to/terraform/code

# Specify output file
python -m review_agent.review_agent /path/to/terraform/code --output audit_log.json

# Advisory mode (no blocking)
python -m review_agent.review_agent /path/to/terraform/code --gate-mode advisory

# With configuration file
python -m review_agent.review_agent /path/to/terraform/code --config config.json
```

### Python API

```python
from review_agent import ReviewAgent

# Create agent
agent = ReviewAgent(config={
    'gate_mode': 'enforcing',
    'required_metadata': ['cost_center', 'environment', 'owner'],
    'gate_config': {
        'CRITICAL': True,
        'HIGH': True,
        'MEDIUM': False,
        'LOW': False
    }
})

# Run review
audit_log = agent.review('/path/to/terraform/code')

# Save results
audit_log.save('review_audit_log.json')

# Check gate status
if audit_log.gate_status == GateStatus.FAIL:
    print("Review failed!")
    for finding in audit_log.findings:
        print(f"{finding.severity.value}: {finding.message}")
```

## Configuration

### Configuration File (JSON)

```json
{
  "gate_mode": "enforcing",
  "gate_config": {
    "CRITICAL": true,
    "HIGH": true,
    "MEDIUM": false,
    "LOW": false
  },
  "required_metadata": [
    "cost_center",
    "business_unit",
    "environment",
    "owner",
    "application",
    "project"
  ],
  "naming_config": {
    "required_prefix": "myorg",
    "environment_required": true
  },
  "doc_config": {
    "min_description_length": 20,
    "strict_mode": true
  },
  "metadata_config": {
    "strict_mode": true
  }
}
```

## Output: ReviewAuditLog

The Review Agent produces a structured JSON output:

```json
{
  "review_id": "uuid",
  "timestamp": "2024-01-09T10:00:00Z",
  "cloud_provider": "aws",
  "cloud_service": "Amazon MSK",
  "standards_available": true,
  "standards_file": "/path/to/Terraform-standards.md",
  "tools_executed": [
    {
      "tool_name": "tflint",
      "version": "0.50.0",
      "executed": true,
      "success": true,
      "findings_count": 5
    }
  ],
  "findings": [
    {
      "finding_id": "secret-aws_access_key-42",
      "rule_id": "secret.aws_access_key",
      "category": "security",
      "severity": "CRITICAL",
      "cloud_provider": "aws",
      "file": "main.tf",
      "line": 42,
      "message": "AWS Access Key ID detected (REDACTED)",
      "remediation": "Remove hardcoded secret. Use AWS Secrets Manager or Terraform variables."
    }
  ],
  "severity_summary": {
    "critical": 1,
    "high": 3,
    "medium": 5,
    "low": 2,
    "info": 1
  },
  "gate_mode": "enforcing",
  "gate_status": "FAIL",
  "human_review_required": true,
  "remediation_guidance": [
    "CRITICAL: 1 critical issue(s) must be resolved immediately."
  ]
}
```

## Validation Rules

### AWS

#### Tagging
- All taggable resources must have required tags
- Tags must include Cost-Center metadata

#### Naming
- Resource names: lowercase with hyphens
- Must include environment identifier
- Maximum 63 characters

#### Security
- No hardcoded AWS access keys
- Encryption enabled by default
- No public access unless explicitly allowed
- Logging enabled

### Azure

#### Tagging
- All resources must have required tags
- Tags must include Cost-Center metadata

#### Naming
- Resource names: lowercase with hyphens
- Must follow Azure naming conventions
- Maximum 63 characters

#### Security
- No hardcoded Azure credentials
- Encryption enabled
- Private endpoints preferred
- Diagnostic logging enabled

### GCP

#### Labeling
- All resources must have required labels
- Labels must include Cost-Center metadata
- Labels: lowercase with underscores or hyphens

#### Naming
- Resource names: lowercase with hyphens
- Must follow GCP naming conventions
- Maximum 63 characters

#### Security
- No hardcoded service account keys
- Encryption enabled
- No public IPs unless required
- Logging enabled

## Integration with CI/CD

### GitHub Actions

```yaml
name: Terraform Review

on:
  pull_request:
    paths:
      - '**.tf'

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      
      - name: Install Review Agent
        run: |
          pip install -r requirements.txt
      
      - name: Run Review Agent
        run: |
          python -m review_agent.review_agent ./terraform \
            --output review_audit_log.json \
            --gate-mode enforcing
      
      - name: Upload Audit Log
        uses: actions/upload-artifact@v3
        with:
          name: review-audit-log
          path: review_audit_log.json
```

### GitLab CI

```yaml
terraform_review:
  stage: validate
  image: python:3.9
  script:
    - pip install -r requirements.txt
    - python -m review_agent.review_agent ./terraform --output review_audit_log.json
  artifacts:
    paths:
      - review_audit_log.json
    reports:
      junit: review_audit_log.json
  only:
    - merge_requests
```

## Terraform Standards File

The Review Agent looks for `Terraform-standards.md` to validate against project-specific standards.

If the file is not found, the agent will:
- Report: `Terraform-standards.md: NOT AVAILABLE`
- Continue with default validation rules
- Flag in the audit log that project-specific standards could not be verified

## Exit Codes

- `0`: Review PASSED or ADVISORY
- `1`: Review FAILED (blocking issues found)

## Limitations

### What It Can Do
- Static code analysis of Terraform HCL
- Security scanning for hardcoded secrets and misconfigurations
- Policy validation (naming, tagging, documentation)
- Integration with TFLint, TFSec, Terraform validate
- Generate structured audit logs
- Gate CI/CD pipelines based on findings

### What It Cannot Do
- Apply or destroy infrastructure
- Modify source code automatically
- Override or bypass configured policies
- Store or rotate secrets
- Perform runtime security testing
- Guarantee complete regulatory compliance
- Make risk acceptance decisions
- Send notifications (must be handled by CI/CD)

## Examples

### Example: Review AWS MSK Module

```bash
python -m review_agent.review_agent ./modules/amazon-msk
```

### Example: Review with Custom Config

```bash
python -m review_agent.review_agent ./terraform --config my-config.json
```

### Example: Advisory Mode

```bash
python -m review_agent.review_agent ./terraform --gate-mode advisory
```

## Troubleshooting

### TFLint Not Found
```
TFLint: TFLint not installed or not in PATH
```
**Solution**: Install TFLint or continue without it (other checks will still run)

### TFSec Not Found
```
TFSec: TFSec not installed or not in PATH
```
**Solution**: Install TFSec or continue without it (secret detection will still run)

### Terraform Init Fails
```
Terraform validate: Terraform init failed
```
**Solution**: Ensure Terraform is installed and providers are available

## Contributing

To extend the Review Agent:

1. Add new validators in `review_agent/` directory
2. Integrate validators in `review_agent.py`
3. Update schemas if needed
4. Add tests

## License

Internal use only - Bank Platform Engineering Standards

## Support

For issues or questions:
- Check the audit log for detailed findings
- Review remediation guidance
- Consult Terraform-standards.md
- Contact Platform Engineering team
