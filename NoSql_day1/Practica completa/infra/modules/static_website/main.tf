resource "google_storage_bucket" "website" {
  project                     = var.project_id
  name                        = var.bucket_name
  location                    = var.bucket_location
  uniform_bucket_level_access = true
  force_destroy               = true

  website {
    main_page_suffix = "index.html"
    not_found_page   = "404.html"
  }
}

# El frontend es público para poder abrirlo sin autenticación durante el lab.
resource "google_storage_bucket_iam_member" "public_read" {
  bucket = google_storage_bucket.website.name
  role   = "roles/storage.objectViewer"
  member = "allUsers"
}

resource "google_storage_bucket_object" "index" {
  name         = "index.html"
  bucket       = google_storage_bucket.website.name
  source       = "${var.frontend_source_dir}/index.html"
  content_type = "text/html; charset=utf-8"
}

resource "google_storage_bucket_object" "not_found" {
  name         = "404.html"
  bucket       = google_storage_bucket.website.name
  source       = "${var.frontend_source_dir}/404.html"
  content_type = "text/html; charset=utf-8"
}

resource "google_storage_bucket_object" "styles" {
  name         = "styles.css"
  bucket       = google_storage_bucket.website.name
  source       = "${var.frontend_source_dir}/styles.css"
  content_type = "text/css; charset=utf-8"
}

resource "google_storage_bucket_object" "app" {
  name         = "app.js"
  bucket       = google_storage_bucket.website.name
  source       = "${var.frontend_source_dir}/app.js"
  content_type = "application/javascript; charset=utf-8"
}

# Este archivo contiene solo una URL pública, nunca credenciales de Google.
resource "google_storage_bucket_object" "config" {
  name         = "config.js"
  bucket       = google_storage_bucket.website.name
  content_type = "application/javascript; charset=utf-8"
  content      = <<-JAVASCRIPT
    window.APP_CONFIG = {
      API_BASE_URL: "${var.api_url}"
    };
  JAVASCRIPT
}
