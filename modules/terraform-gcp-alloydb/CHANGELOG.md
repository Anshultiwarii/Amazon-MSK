# Changelog

All notable changes to the GCP AlloyDB Terraform Module will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2025-01-10

### Added

#### Core Features
- Initial release of GCP AlloyDB Terraform module
- Support for Google AlloyDB for PostgreSQL deployment
- Multi-environment support (dev, staging, prod)
- 3-tier architecture compliance (Module, Product, Foundation)

#### Cluster Configuration
- AlloyDB cluster creation with configurable cluster type (HIGHLY_AVAILABLE, PRIMARY)
- Support for PostgreSQL 14 and PostgreSQL 15
- Configurable region deployment (asia-south1, us-central1, europe-west1)
- Deletion protection for production safety

#### Instance Configuration
- Primary instance deployment with configurable machine types
- Support for REGIONAL (multi-zone) and ZONAL (single-zone) availability
- Read pool support for read scaling (1-20 nodes)
- Configurable machine types for primary and read pool instances

#### Security Features
- Private networking only (no public IP support for compliance)
- TLS encryption enforcement (ENCRYPTED_ONLY mode)
- IAM authentication enabled by default
- Support for customer-managed encryption keys (CMEK)
- Google-managed encryption by default
- Comprehensive database flags for security and audit logging
- Connection logging (connections, disconnections, duration)
- Query logging for audit compliance

#### Backup & Recovery
- Continuous backup support with point-in-time recovery (PITR)
- Configurable backup retention (1-35 days)
- Configurable backup window (HH:MM UTC format)
- Automated backup policies with weekly schedules
- Encryption support for backups (Google-managed or CMEK)

#### Monitoring & Observability
- Query Insights integration for performance monitoring
- Cloud Monitoring alert policies for production environments
  - High CPU utilization alert (> 80%)
  - High memory utilization alert (> 85%)
  - High disk utilization alert (> 80%)
- Configurable database flags for logging and monitoring

#### Validation & Compliance
- Input validation for all required and optional variables
- Environment validation (dev, staging, prod)
- Region validation (approved regions only)
- Naming convention validation (GCP standards)
- Production security checks:
  - Public IP must be disabled
  - SSL mode must be ENCRYPTED_ONLY
  - Cluster type must be HIGHLY_AVAILABLE
  - Continuous backup must be enabled
  - Deletion protection must be enabled
- Backup retention validation (1-35 days)
- Machine type validation (db-standard, db-highmem, db-highcpu)

#### Labels & Metadata
- Automatic labeling with environment, cloud provider, service
- Support for custom user-defined labels
- Label validation (GCP naming standards)
- Compliance framework metadata (PCI-DSS, SOC2, GDPR, RBI, ISO 27001)

#### Outputs
- 18 non-sensitive outputs (cluster info, instance info, configuration)
- 3 sensitive outputs (connection string, connection name, initial password)
- Comprehensive metadata outputs (region, project, environment, labels)

#### Documentation
- Comprehensive README with usage examples
- Development and production configuration examples
- Secret Manager integration example
- Security and compliance documentation
- Monitoring and alerting documentation
- Backup and recovery procedures
- High availability documentation
- Migration guide (Cloud SQL and on-premises PostgreSQL)
- Troubleshooting guide
- Best practices guide

#### Compliance
- PCI-DSS v3.2.1 compliance
- SOC 2 Type II compliance
- GDPR compliance
- RBI Guidelines (India) compliance
- ISO 27001 compliance

### Security

- **Encryption at Rest**: Google-managed encryption by default, CMEK optional
- **Encryption in Transit**: TLS 1.2+ enforced via ssl_mode = ENCRYPTED_ONLY
- **Private Networking**: No public IP, Private Service Connect only
- **IAM Authentication**: Cloud IAM authentication enabled by default
- **Audit Logging**: Connection and query logging enabled
- **Deletion Protection**: Prevents accidental deletion of production databases
- **Sensitive Data Handling**: Passwords and connection strings marked sensitive
- **Secret Management**: Integration with Google Secret Manager

### Dependencies

- Terraform >= 1.5.0
- hashicorp/google provider >= 5.0.0, < 6.0.0
- hashicorp/random provider >= 3.5.0

### Breaking Changes

None (initial release)

### Deprecated

None (initial release)

### Removed

None (initial release)

### Fixed

None (initial release)

### Known Issues

1. **Database Schema**: Module creates cluster and instances but not database schema (tables, indexes). Schema must be managed separately via migration tools.
2. **IAM Principals**: Module does not create IAM bindings for specific users/service accounts. Consumer must configure IAM bindings.
3. **VPC Configuration**: Module requires existing VPC network. Consumer must create VPC or use Product tier.
4. **Monitoring Alerts**: Alert policies require notification channels to be pre-configured by consumer.
5. **CMEK Key Creation**: Module accepts KMS key name but does not create the key. Consumer must create KMS key separately if CMEK is required.

### Migration Notes

None (initial release)

### Contributors

- Terraform_Engineer_Agent (Initial implementation)
- Terraform_Architect_Agent (Interface design)

---

## Version History

- **1.0.0** (2025-01-10): Initial release

---

## Upgrade Guide

None (initial release)

---

## Future Roadmap

### Planned Features (Future Versions)

- Support for cross-region replication
- Support for multiple read pools
- Integration with Cloud SQL Proxy alternatives
- Support for PostgreSQL 16 when available
- Automated schema migration support
- Enhanced monitoring dashboards
- Cost optimization recommendations
- Automated performance tuning
- Multi-region disaster recovery
- Advanced backup strategies (incremental, differential)

### Under Consideration

- Integration with Terraform Cloud/Enterprise
- Support for AlloyDB Omni (on-premises)
- Advanced security features (VPC Service Controls, Private Google Access)
- Automated compliance reporting
- Cost allocation and chargeback reporting

---

## Support

For issues, questions, or feature requests, please contact your platform team or cloud architect.

## License

This module is proprietary and intended for internal use only.
