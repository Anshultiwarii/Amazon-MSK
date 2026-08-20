# Review Agent - Deployment Guide

## Quick Start

### 1. Verify Installation

```bash
cd /path/to/src
python3 -m py_compile review_agent/*.py
echo "All modules compiled successfully!"
```

### 2. Run Your First Review

```bash
# Review the Amazon MSK module
python3 -m review_agent.review_agent ./modules/amazon-msk

# Output will be saved to: review_audit_log.json
```

### 3. Check the Results

```bash
# View the audit log
cat review_audit_log.json | python3 -m json.tool

# Check gate status
grep -A 2 '"gate_status"' review_audit_log.json
```

## Installation

### Prerequisites

**Required:**
- Python 3.7 or higher

**Optional (for enhanced scanning):**
```bash
# Install TFLint
curl -s https://raw.githubusercontent.com/terraform-linters/tflint/master/install_linux.sh | bash

# Install TFSec
curl -s https://raw.githubusercontent.com/aquasecurity/tfsec/master/scripts/install_linux.sh | bash

# Install Terraform
wget https://releases.hashicorp.com/terraform/1.6.0/terraform_1.6.0_linux_amd64.zip
unzip terraform_1.6.0_linux_amd64.zip
sudo mv terraform /usr/local/bin/
```

**Note:** The Review Agent will work without these tools, but will have reduced scanning capabilities.

### Python Dependencies

The Review Agent uses only Python standard library modules:
- `dataclasses`
- `datetime`
- `enum`
- `json`
- `pathlib`
- `re`
- `subprocess`
- `typing`

No additional `pip install` required!

## Usage Examples

### Example 1: Basic Review

```bash
python3 -m review_agent.review_agent ./terraform
```

**Output:**
```
[Review Agent] Detecting cloud provider and service...
[Review Agent] Detected: aws - Amazon MSK
[Review Agent] Found 5 Terraform files

[Review Agent] Running static analysis tools...
  - Running TFLint...
    TFLint: 3 findings
  - Running Terraform validate...
    Terraform validate: 0 findings

[Review Agent] Running security scanners...
  - Running TFSec...
    TFSec: 2 findings
  - Running secret detection...
    Secret detection: 0 findings

[Review Agent] Running policy validators...
  - Validating naming conventions...
    Naming: 4 findings
  - Validating metadata/tagging (Cost-Center Policy)...
    Metadata: 2 findings
  - Validating documentation...
    Documentation: 3 findings

================================================================================
REVIEW AUDIT SUMMARY
================================================================================
Review ID: abc-123-def-456
Cloud Provider: aws
Cloud Service: Amazon MSK
Files Scanned: 5
Standards File: AVAILABLE

SEVERITY SUMMARY:
  CRITICAL: 0
  HIGH:     2
  MEDIUM:   5
  LOW:      3
  INFO:     1
  TOTAL:    11

CATEGORY SUMMARY:
  Security:       2
  Metadata:       2
  Naming:         4
  Documentation:  3
  Policy:         0

TOOLS EXECUTED:
  ✓ tflint v0.50.0
  ✓ terraform validate v1.6.0
  ✓ tfsec v1.28.0

GATE STATUS:
  Mode:   ENFORCING
  Status: FAIL
  Human Review Required: True

REMEDIATION GUIDANCE:
  1. HIGH: 2 high-severity issue(s) require attention.
  2. Metadata: 2 metadata/tagging finding(s).
  3. Naming: 4 naming convention finding(s).

Review Duration: 1234ms
================================================================================

Review audit log saved to: review_audit_log.json

❌ REVIEW FAILED - Gate status: FAIL
```

### Example 2: Advisory Mode

```bash
python3 -m review_agent.review_agent ./terraform --gate-mode advisory
```

In advisory mode, findings are reported but do not block the pipeline.

### Example 3: Custom Output Location

```bash
python3 -m review_agent.review_agent ./terraform --output /tmp/audit.json
```

### Example 4: With Configuration File

Create `config.json`:
```json
{
  "gate_mode": "enforcing",
  "gate_config": {
    "CRITICAL": true,
    "HIGH": true,
    "MEDIUM": true,
    "LOW": false
  },
  "required_metadata": [
    "cost_center",
    "business_unit",
    "environment",
    "owner",
    "application"
  ]
}
```

Run:
```bash
python3 -m review_agent.review_agent ./terraform --config config.json
```

### Example 5: Python API

```python
from review_agent import ReviewAgent, GateStatus

# Create agent
agent = ReviewAgent(config={
    'gate_mode': 'enforcing',
    'required_metadata': ['cost_center', 'environment', 'owner']
})

# Run review
audit_log = agent.review('./terraform')

# Check results
print(f"Gate Status: {audit_log.gate_status.value}")
print(f"Total Findings: {audit_log.severity_summary.total()}")
print(f"Critical: {audit_log.severity_summary.critical}")
print(f"High: {audit_log.severity_summary.high}")

# Save audit log
audit_log.save('audit_log.json')

# Process findings
for finding in audit_log.findings:
    if finding.severity.value in ['CRITICAL', 'HIGH']:
        print(f"{finding.severity.value}: {finding.message}")
        print(f"  File: {finding.file}:{finding.line}")
        print(f"  Remediation: {finding.remediation}")

# Exit with appropriate code
import sys
if audit_log.gate_status == GateStatus.FAIL:
    sys.exit(1)
else:
    sys.exit(0)
```

## CI/CD Integration

### GitHub Actions

Create `.github/workflows/terraform-review.yml`:

```yaml
name: Terraform Review

on:
  pull_request:
    paths:
      - '**.tf'
      - 'terraform/**'

jobs:
  review:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      
      - name: Install TFLint (optional)
        run: |
          curl -s https://raw.githubusercontent.com/terraform-linters/tflint/master/install_linux.sh | bash
      
      - name: Install TFSec (optional)
        run: |
          curl -s https://raw.githubusercontent.com/aquasecurity/tfsec/master/scripts/install_linux.sh | bash
      
      - name: Run Review Agent
        run: |
          cd src
          python3 -m review_agent.review_agent ../terraform \
            --output review_audit_log.json \
            --gate-mode enforcing
      
      - name: Upload Audit Log
        if: always()
        uses: actions/upload-artifact@v3
        with:
          name: review-audit-log
          path: src/review_audit_log.json
      
      - name: Comment PR with Results
        if: failure()
        uses: actions/github-script@v6
        with:
          script: |
            const fs = require('fs');
            const audit = JSON.parse(fs.readFileSync('src/review_audit_log.json', 'utf8'));
            
            const comment = `## ❌ Terraform Review Failed\n\n` +
              `**Severity Summary:**\n` +
              `- CRITICAL: ${audit.severity_summary.critical}\n` +
              `- HIGH: ${audit.severity_summary.high}\n` +
              `- MEDIUM: ${audit.severity_summary.medium}\n` +
              `- LOW: ${audit.severity_summary.low}\n\n` +
              `Please review the findings and update your code.`;
            
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.repo,
              body: comment
            });
```

### GitLab CI

Create `.gitlab-ci.yml`:

```yaml
stages:
  - validate

terraform_review:
  stage: validate
  image: python:3.9
  
  before_script:
    # Install optional tools
    - curl -s https://raw.githubusercontent.com/terraform-linters/tflint/master/install_linux.sh | bash
    - curl -s https://raw.githubusercontent.com/aquasecurity/tfsec/master/scripts/install_linux.sh | bash
  
  script:
    - cd src
    - python3 -m review_agent.review_agent ../terraform --output review_audit_log.json
  
  artifacts:
    when: always
    paths:
      - src/review_audit_log.json
    reports:
      junit: src/review_audit_log.json
  
  only:
    - merge_requests
    - main
```

### Jenkins Pipeline

```groovy
pipeline {
    agent any
    
    stages {
        stage('Terraform Review') {
            steps {
                script {
                    sh '''
                        cd src
                        python3 -m review_agent.review_agent ../terraform \
                            --output review_audit_log.json \
                            --gate-mode enforcing
                    '''
                }
            }
            
            post {
                always {
                    archiveArtifacts artifacts: 'src/review_audit_log.json', fingerprint: true
                    
                    script {
                        def audit = readJSON file: 'src/review_audit_log.json'
                        
                        if (audit.gate_status == 'FAIL') {
                            error("Terraform Review Failed: ${audit.severity_summary.critical} CRITICAL, ${audit.severity_summary.high} HIGH findings")
                        }
                    }
                }
            }
        }
    }
}
```

## Configuration

### Gate Configuration

Control which severity levels block the pipeline:

```json
{
  "gate_config": {
    "CRITICAL": true,   // Block on CRITICAL
    "HIGH": true,       // Block on HIGH
    "MEDIUM": false,    // Don't block on MEDIUM
    "LOW": false        // Don't block on LOW
  }
}
```

### Metadata Requirements

Customize required tags/labels:

```json
{
  "required_metadata": [
    "cost_center",
    "business_unit",
    "environment",
    "owner",
    "application",
    "project",
    "data_classification"
  ]
}
```

### Naming Configuration

```json
{
  "naming_config": {
    "required_prefix": "mybank",
    "required_suffix": null,
    "environment_required": true
  }
}
```

### Documentation Configuration

```json
{
  "doc_config": {
    "min_description_length": 20,
    "strict_mode": true
  }
}
```

## Output Format

The ReviewAuditLog is a structured JSON document:

```json
{
  "review_id": "unique-uuid",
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
      "findings_count": 3,
      "execution_time_ms": 234
    }
  ],
  
  "findings": [
    {
      "finding_id": "metadata-aws-missing-tags-kafka_cluster",
      "rule_id": "metadata.aws.tags_required",
      "category": "metadata",
      "severity": "HIGH",
      "cloud_provider": "aws",
      "file": "main.tf",
      "line": null,
      "resource": "aws_msk_cluster.kafka_cluster",
      "message": "Resource 'kafka_cluster' is missing required tags block",
      "policy_reference": "Cost-Center Metadata Policy",
      "remediation": "Add tags block with required metadata: cost_center, business_unit, environment, owner, application, project"
    }
  ],
  
  "severity_summary": {
    "critical": 0,
    "high": 2,
    "medium": 5,
    "low": 3,
    "info": 1
  },
  
  "gate_mode": "enforcing",
  "gate_status": "FAIL",
  "human_review_required": true,
  
  "remediation_guidance": [
    "HIGH: 2 high-severity issue(s) require attention.",
    "Metadata: 2 metadata/tagging finding(s)."
  ]
}
```

## Troubleshooting

### Issue: TFLint not found

**Symptom:**
```
TFLint: TFLint not installed or not in PATH
```

**Solution:**
- Install TFLint (optional): `curl -s https://raw.githubusercontent.com/terraform-linters/tflint/master/install_linux.sh | bash`
- Or continue without it - other checks will still run

### Issue: Terraform init fails

**Symptom:**
```
Terraform validate: Terraform init failed
```

**Solution:**
- Ensure Terraform is installed
- Check provider configuration
- Ensure network access to provider registry

### Issue: No findings reported

**Symptom:**
All tools show 0 findings

**Solution:**
- Check that Terraform files exist in the specified directory
- Verify file extensions are `.tf`
- Check file permissions

### Issue: Gate always passes

**Symptom:**
Findings reported but gate status is PASS

**Solution:**
- Check gate configuration
- Verify severity levels of findings
- Ensure gate_mode is "enforcing"

## Best Practices

### 1. Run Review Early and Often

```bash
# Run before committing
git add .
python3 -m review_agent.review_agent ./terraform
git commit -m "..."
```

### 2. Use Advisory Mode During Development

```bash
# Development: advisory mode
python3 -m review_agent.review_agent ./terraform --gate-mode advisory

# Production: enforcing mode
python3 -m review_agent.review_agent ./terraform --gate-mode enforcing
```

### 3. Integrate into Pre-commit Hooks

Create `.git/hooks/pre-commit`:

```bash
#!/bin/bash
cd src
python3 -m review_agent.review_agent ../terraform --gate-mode enforcing
if [ $? -ne 0 ]; then
    echo "Review failed. Commit aborted."
    exit 1
fi
```

### 4. Archive Audit Logs

```bash
# Save audit logs with timestamp
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
python3 -m review_agent.review_agent ./terraform --output audit_${TIMESTAMP}.json
```

## Support

For issues or questions:

1. Check `REVIEW_AGENT_README.md` for detailed documentation
2. Review `Terraform-standards.md` for coding standards
3. Run `review_agent_example.py` for usage examples
4. Check the audit log for detailed findings and remediation guidance
5. Contact Platform Engineering team

## Next Steps

1. ✅ Review the implementation in `src/review_agent/`
2. ✅ Read `REVIEW_AGENT_README.md` for detailed documentation
3. ✅ Review `Terraform-standards.md` for coding standards
4. ✅ Run `review_agent_example.py` to see examples
5. ✅ Test on your Terraform code
6. ✅ Integrate into CI/CD pipeline
7. ✅ Configure gate thresholds for your organization
8. ✅ Customize required metadata fields

---

**Review Agent Status: READY FOR DEPLOYMENT** ✅
