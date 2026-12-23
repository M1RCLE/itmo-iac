terraform {
  required_version = ">= 1.5, < 2.0"
  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = ">= 0.140, < 1.0"
    }
  }
}

provider "yandex" {
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
}

data "yandex_compute_image" "ubuntu" {
  image_id = var.image_id
}

resource "yandex_vpc_network" "cluster" {
  name = "itmo-iac"
}

resource "yandex_vpc_subnet" "cluster" {
  for_each       = local.nodes
  name           = "itmo-iac-${each.key}"
  network_id     = yandex_vpc_network.cluster.id
  zone           = each.value.zone
  v4_cidr_blocks = [each.value.cidr]
}

resource "yandex_vpc_security_group" "nodes" {
  name       = "itmo-iac-nodes"
  network_id = yandex_vpc_network.cluster.id

  ingress {
    protocol       = "TCP"
    port           = 22
    v4_cidr_blocks = [var.operator_cidr]
  }
  ingress {
    protocol          = "ANY"
    predefined_target = "self_security_group"
  }
  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

locals {
  nodes = {
    cp1     = { cpus = 2, ram = 4096, zone = var.control_plane_zone, cidr = "10.77.0.0/24" }
    worker1 = { cpus = var.worker_cpus, ram = var.worker_ram_mb, zone = var.worker_zone, cidr = "10.77.1.0/24" }
  }
}

resource "yandex_compute_instance" "node" {
  for_each                  = local.nodes
  name                      = "itmo-iac-${each.key}"
  zone                      = each.value.zone
  platform_id               = "standard-v3"
  allow_stopping_for_update = true

  resources {
    cores  = each.value.cpus
    memory = each.value.ram / 1024
  }

  boot_disk {
    auto_delete = true
    initialize_params {
      image_id = data.yandex_compute_image.ubuntu.id
      size     = 20
      type     = "network-hdd"
    }
  }

  network_interface {
    subnet_id          = yandex_vpc_subnet.cluster[each.key].id
    security_group_ids = [yandex_vpc_security_group.nodes.id]
    nat                = true
  }

  metadata = {
    ssh-keys = "ubuntu:${trimspace(file(pathexpand(var.public_key_path)))}"
  }
}

locals {
  hosts = { for name, vm in yandex_compute_instance.node : name => {
    expected_cpus   = local.nodes[name].cpus
    expected_ram_mb = local.nodes[name].ram
    ansible_host    = vm.network_interface[0].nat_ip_address
    private_ip      = vm.network_interface[0].ip_address
  } }
}

output "inventory" {
  value = {
    all = { children = { cluster = {
      vars = {
        ansible_user    = "ubuntu"
        cluster_users   = var.cluster_users
        project_version = var.project_version
      }
      children = {
        control_plane = { hosts = { cp1 = local.hosts.cp1 } }
        workers       = { hosts = { worker1 = local.hosts.worker1 } }
      }
    } } }
  }
}
