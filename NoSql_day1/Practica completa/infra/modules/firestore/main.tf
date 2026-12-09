# La base por defecto es suficiente para este laboratorio. Su ubicación no se
# puede cambiar después de crearla.
resource "google_firestore_database" "default" {
  project                     = var.project_id
  name                        = "(default)"
  location_id                 = var.location
  type                        = "FIRESTORE_NATIVE"
  concurrency_mode            = "OPTIMISTIC"
  app_engine_integration_mode = "DISABLED"

  # La práctica usa un proyecto aislado. terraform destroy elimina también
  # los documentos generados durante la sesión.
  delete_protection_state = "DELETE_PROTECTION_DISABLED"
  deletion_policy         = "DELETE"
}

# Firestore necesita este índice para category == valor + created_at DESC.
resource "google_firestore_index" "messages_by_category_and_created_at" {
  project    = var.project_id
  database   = google_firestore_database.default.name
  collection = var.collection_name

  fields {
    field_path = "category"
    order      = "ASCENDING"
  }

  fields {
    field_path = "created_at"
    order      = "DESCENDING"
  }
}
