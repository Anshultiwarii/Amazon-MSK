# Example AWS ElastiCache Terraform configuration for testing Review Agent
# This example intentionally contains violations to demonstrate the Review Agent's capabilities

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
}

variable "projectName" {
  # Missing description - VIOLATION
  type = string
}

variable "subnet_ids" {
  description = "List of subnet IDs for the ElastiCache subnet group"
  type        = list(string)
}

variable "vpc_id" {
  description = "VPC ID where ElastiCache will be deployed"
  type        = string
}

# Security group for ElastiCache
resource "aws_security_group" "elasticache_sg" {
  name        = "${var.environment}-elasticache-sg"
  description = "Security group for ElastiCache Redis cluster"
  vpc_id      = var.vpc_id

  ingress {
    from_port   = 6379
    to_port     = 6379
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]  # Public access - SECURITY VIOLATION
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # Missing required tags - METADATA VIOLATION
}

resource "aws_elasticache_subnet_group" "redis_subnet" {
  name       = "${var.environment}-redis-subnet-group"
  subnet_ids = var.subnet_ids

  # Missing required tags - METADATA VIOLATION
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "${var.environment}-redis"
  replication_group_description = "Redis cluster for application cache"
  node_type                  = "cache.t3.micro"
  number_cache_clusters      = 2
  port                       = 6379
  parameter_group_name       = "default.redis7"
  subnet_group_name          = aws_elasticache_subnet_group.redis_subnet.name
  security_group_ids         = [aws_security_group.elasticache_sg.id]
  
  automatic_failover_enabled = true
  multi_az_enabled          = true
  
  # Missing encryption at rest - SECURITY VIOLATION
  # at_rest_encryption_enabled = true
  
  # Missing encryption in transit - SECURITY VIOLATION
  # transit_encryption_enabled = true
  
  # Missing auth token - SECURITY VIOLATION
  # auth_token = var.redis_auth_token
  
  snapshot_retention_limit = 5
  snapshot_window         = "03:00-05:00"
  maintenance_window      = "mon:05:00-mon:07:00"

  # Missing required tags - METADATA VIOLATION
  tags = {
    Name = "${var.environment}-redis"
    # Missing: cost_center, business_unit, owner, application, project, managed_by
  }
}

output "redis_endpoint" {
  # Missing description - DOCUMENTATION VIOLATION
  value = aws_elasticache_replication_group.redis.primary_endpoint_address
}

output "redis_port" {
  description = "Redis port"
  value       = aws_elasticache_replication_group.redis.port
}
