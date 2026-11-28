terraform {
  required_providers {
    google = {
      source = "hashicorp/google"
    }
  }
}

resource "google_firestore_database" "lab" {
  project                 = var.project_id
  name                    = var.name
  location_id             = var.location
  type                    = "FIRESTORE_NATIVE"
  delete_protection_state = "DELETE_PROTECTION_DISABLED"
  deletion_policy         = "DELETE"
}

