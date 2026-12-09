output "database_name" {
  description = "Nombre de la base Firestore gestionada."
  value       = google_firestore_database.default.name
}

output "collection_name" {
  description = "Nombre de la colección utilizada por la API."
  value       = var.collection_name
}
