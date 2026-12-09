output "website_url" {
  description = "URL HTTPS pública de objeto para abrir el frontend."
  value       = "https://storage.googleapis.com/${google_storage_bucket.website.name}/index.html"
}
