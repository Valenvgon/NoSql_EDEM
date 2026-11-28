resource "google_project_service" "bigtable" {
  for_each = toset(["bigtable.googleapis.com", "bigtableadmin.googleapis.com"])

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

module "bigtable" {
  source         = "./modules/Bigtable"
  project_id     = var.project_id
  instance_id    = var.instance_id
  zone           = var.zone
  enable_replica = var.enable_replica
  replica_zone   = var.replica_zone

  depends_on = [google_project_service.bigtable]
}

output "instance_id" {
  value = module.bigtable.instance_id
}

output "table_id" {
  value = module.bigtable.table_id
}

output "profiles" {
  value = module.bigtable.profiles
}
