output "website_url" {
  description = "URL HTTPS pública de objeto para abrir el frontend del laboratorio."
  value       = module.static_website.website_url
}

output "api_url" {
  description = "URL pública del servicio Cloud Run."
  value       = module.cloud_run_api.url
}

output "cloud_run_service_account" {
  description = "Cuenta de servicio dedicada que usa el backend para Firestore."
  value       = module.cloud_run_api.service_account_email
}
