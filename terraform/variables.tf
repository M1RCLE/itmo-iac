variable "cloud_id" {
  type = string
}

variable "folder_id" {
  type = string
}

variable "image_id" {
  description = "Yandex Cloud ID of an Ubuntu Server 24.04 amd64 cloud image"
  type        = string
}

variable "control_plane_zone" {
  type = string
}

variable "worker_zone" {
  type = string
}

variable "operator_cidr" {
  description = "Public IPv4 address of the Ansible controller with /32"
  type        = string
  validation {
    condition     = can(cidrnetmask(var.operator_cidr)) && endswith(var.operator_cidr, "/32")
    error_message = "Use the controller public IPv4 address with /32."
  }
}

variable "public_key_path" {
  type = string
}

variable "worker_cpus" {
  type = number
}
variable "worker_ram_mb" {
  type = number
}
variable "project_version" {
  type = string
}
variable "cluster_users" {
  type = list(string)
}
