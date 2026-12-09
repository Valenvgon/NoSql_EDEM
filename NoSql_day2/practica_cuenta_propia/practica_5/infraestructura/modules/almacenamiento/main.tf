variable "project_id" { type = string }
variable "bucket_name" { type = string }
variable "location" { type = string }
resource "google_storage_bucket" "documentos" {
  project                     = var.project_id
  name                        = var.bucket_name
  location                    = var.location
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
}
output "bucket_name" { value = google_storage_bucket.documentos.name }
