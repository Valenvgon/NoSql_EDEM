terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
  }
}

provider "google" {
  project = var.project_id
}

resource "google_storage_bucket" "curriculum" {
  name                        = var.bucket_name
  location                    = var.location
  uniform_bucket_level_access = true
  force_destroy               = true

  website {
    main_page_suffix = "index.html"
    not_found_page   = "404.html"
  }
}

# Permite a cualquier persona leer los archivos del bucket.
resource "google_storage_bucket_iam_member" "public_read" {
  bucket = google_storage_bucket.curriculum.name
  role   = "roles/storage.objectViewer"
  member = "allUsers"
}
