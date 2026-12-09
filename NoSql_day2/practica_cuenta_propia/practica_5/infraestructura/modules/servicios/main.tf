variable "project_id" { type = string }
resource "google_project_service" "api" {
  for_each = toset([
    "storage.googleapis.com", "bigquery.googleapis.com",
    "bigqueryconnection.googleapis.com", "aiplatform.googleapis.com",
    "documentai.googleapis.com", "serviceusage.googleapis.com"
  ])
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}
