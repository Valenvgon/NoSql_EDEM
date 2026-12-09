output "url" {
  description = "URL HTTPS pública de la API Cloud Run."
  value       = google_cloud_run_v2_service.api.uri
}

output "service_account_email" {
  description = "Cuenta de servicio dedicada que usa la API."
  value       = google_service_account.cloud_run.email
}
