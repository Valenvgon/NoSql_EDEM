output "bucket_name" {
  description = "Nombre del bucket al que subir los archivos manualmente."
  value       = google_storage_bucket.curriculum.name
}

output "website_url" {
  description = "URL pública del archivo index.html una vez subido."
  value       = "https://storage.googleapis.com/${google_storage_bucket.curriculum.name}/index.html"
}
