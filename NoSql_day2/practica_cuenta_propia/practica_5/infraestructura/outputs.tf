output "project_id" { value = var.project_id }
output "location" { value = var.location }
output "bucket_name" { value = module.almacenamiento.bucket_name }
output "bucket_uri" { value = "gs://${module.almacenamiento.bucket_name}" }
output "dataset_id" { value = module.bigquery.dataset_id }
output "connection_id" { value = module.bigquery.connection_id }
output "connection_service_account" { value = module.bigquery.service_account }
