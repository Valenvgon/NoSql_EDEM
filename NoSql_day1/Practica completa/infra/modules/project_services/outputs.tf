output "enabled_services" {
  description = "APIs gestionadas por el módulo."
  value       = keys(google_project_service.required)
}
