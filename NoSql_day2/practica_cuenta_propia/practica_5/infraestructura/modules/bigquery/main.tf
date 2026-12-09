variable "project_id" { type = string }
variable "dataset_id" { type = string }
variable "connection_id" { type = string }
variable "location" { type = string }
variable "bucket_name" { type = string }

resource "google_bigquery_dataset" "rag" {
  project                    = var.project_id
  dataset_id                 = var.dataset_id
  location                   = var.location
  delete_contents_on_destroy = false
}
resource "google_bigquery_connection" "rag" {
  project       = var.project_id
  connection_id = var.connection_id
  location      = var.location
  cloud_resource {}
}
resource "google_project_iam_member" "vertex" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_bigquery_connection.rag.cloud_resource[0].service_account_id}"
}
resource "google_project_iam_member" "documentai" {
  project = var.project_id
  role    = "roles/documentai.editor"
  member  = "serviceAccount:${google_bigquery_connection.rag.cloud_resource[0].service_account_id}"
}
resource "google_storage_bucket_iam_member" "lectura" {
  bucket = var.bucket_name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_bigquery_connection.rag.cloud_resource[0].service_account_id}"
}
output "dataset_id" { value = google_bigquery_dataset.rag.dataset_id }
output "connection_id" { value = google_bigquery_connection.rag.connection_id }
output "service_account" { value = google_bigquery_connection.rag.cloud_resource[0].service_account_id }
