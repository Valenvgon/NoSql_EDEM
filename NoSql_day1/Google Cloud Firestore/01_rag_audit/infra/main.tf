resource "google_project_service" "firestore" {
  project            = var.project_id
  service            = "firestore.googleapis.com"
  disable_on_destroy = false
}

moved {
  from = google_firestore_database.lab
  to   = module.firestore.google_firestore_database.lab
}

moved {
  from = google_firestore_index.user_conversations
  to   = module.firestore.google_firestore_index.indexes["user_conversations"]
}

module "firestore" {
  source     = "./modules/Firestore"
  project_id = var.project_id
  location   = var.location
  name       = "rag-lab"
  indexes = {
    user_conversations = {
      collection = "conversations"
      fields = [
        { field_path = "user_id", order = "ASCENDING" },
        { field_path = "last_activity_at", order = "DESCENDING" },
      ]
    }
  }
  depends_on = [google_project_service.firestore]
}

output "database_id" {
  value = module.firestore.database_id
}
