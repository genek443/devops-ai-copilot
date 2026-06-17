variable "environment" {
  description = "Deployment environment (dev / staging / production)"
  type        = string
  default     = "production"
  validation {
    condition     = contains(["dev", "staging", "production"], var.environment)
    error_message = "environment must be dev, staging, or production."
  }
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "eastus"
}

variable "project" {
  description = "Project name, used as a naming prefix"
  type        = string
  default     = "copilot"
}

variable "aks_node_count" {
  description = "Initial AKS system node pool size"
  type        = number
  default     = 2
}

variable "aks_node_vm_size" {
  description = "AKS node VM SKU"
  type        = string
  default     = "Standard_D2s_v3"
}

variable "anthropic_api_key" {
  description = "Anthropic API key for the AI Copilot service — stored in Key Vault"
  type        = string
  sensitive   = true
}
