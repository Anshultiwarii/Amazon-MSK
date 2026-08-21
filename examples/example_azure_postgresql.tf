# Example Azure PostgreSQL Terraform configuration for testing Review Agent
# This example intentionally contains violations to demonstrate the Review Agent's capabilities

variable "resource_group_name" {
  description = "Name of the Azure resource group"
  type        = string
}

variable "location" {
  description = "Azure region for resources"
  type        = string
}

variable "env" {
  # Missing description - DOCUMENTATION VIOLATION
  type = string
}

variable "db_password" {
  description = "Database administrator password"
  type        = string
  sensitive   = true
}

resource "azurerm_postgresql_flexible_server" "PostgreSQLServer" {  # Naming violation - should be lowercase_with_underscores
  name                = "${var.env}-postgresql-server"
  resource_group_name = var.resource_group_name
  location            = var.location
  
  administrator_login    = "psqladmin"
  administrator_password = "P@ssw0rd123!"  # Hardcoded password - CRITICAL SECURITY VIOLATION
  
  sku_name   = "B_Standard_B1ms"
  storage_mb = 32768
  version    = "13"
  
  backup_retention_days        = 7
  geo_redundant_backup_enabled = false  # Should be true for production - POLICY VIOLATION
  
  # Public network access enabled - SECURITY VIOLATION
  public_network_access_enabled = true
  
  # Missing tags - METADATA VIOLATION
}

resource "azurerm_postgresql_flexible_server_database" "main_db" {
  name      = "application_db"
  server_id = azurerm_postgresql_flexible_server.PostgreSQLServer.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

resource "azurerm_postgresql_flexible_server_firewall_rule" "allow_all" {
  name             = "allow-all-ips"
  server_id        = azurerm_postgresql_flexible_server.PostgreSQLServer.id
  start_ip_address = "0.0.0.0"  # Allows all IPs - CRITICAL SECURITY VIOLATION
  end_ip_address   = "255.255.255.255"
}

output "server_fqdn" {
  description = "Fully qualified domain name of the PostgreSQL server"
  value       = azurerm_postgresql_flexible_server.PostgreSQLServer.fqdn
}

output "db_name" {
  description = "value"  # Meaningless description - DOCUMENTATION VIOLATION
  value       = azurerm_postgresql_flexible_server_database.main_db.name
}
