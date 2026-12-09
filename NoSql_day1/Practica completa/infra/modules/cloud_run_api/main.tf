locals {
  cors_origins_csv = join(",", var.cors_origins)
}

# Esta es la identidad del proceso en Cloud Run. No se crea ni descarga
# ninguna clave JSON: el runtime entrega Application Default Credentials.
resource "google_service_account" "cloud_run" {
  project      = var.project_id
  account_id   = var.service_account_name
  display_name = "EDEM NoSQL Cloud Run"
}

resource "google_project_iam_member" "cloud_run_firestore_user" {
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.cloud_run.email}"
}

# Solo Terraform y Cloud Run usan este bucket. El navegador no recibe acceso.
resource "google_storage_bucket" "source" {
  project                     = var.project_id
  name                        = var.source_bucket
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = true
}

# Empaqueta el código y vendor/. Cloud Run ejecuta este archivo preempaquetado
# directamente, por lo que vendor/ contiene las dependencias Linux x86_64.
data "archive_file" "source" {
  type        = "tar.gz"
  source_dir  = var.backend_source_dir
  output_path = "${path.root}/.terraform/edem-nosql-api-source.tar.gz"
  excludes = [
    ".venv/**",
    ".pytest_cache/**",
    "**/__pycache__/**",
    "Dockerfile",
    "tests/**",
  ]
}

resource "google_storage_bucket_object" "source" {
  provider = google-beta

  name         = "edem-nosql-api-${data.archive_file.source.output_md5}.tar.gz"
  bucket       = google_storage_bucket.source.name
  source       = data.archive_file.source.output_path
  content_type = "application/gzip"
}

# El bloque source_code (Google Beta) ejecuta el archivo preempaquetado sobre
# el runtime Python 3.12. No se invoca gcloud ni un script de build.
resource "google_cloud_run_v2_service" "api" {
  provider = google-beta

  name                = var.service_name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_ALL"
  deletion_protection = false

  template {
    service_account = google_service_account.cloud_run.email

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image          = "scratch"
      # Python 3.12 está soportado en el stack google-22, no en google-24.
      base_image_uri = "us-central1-docker.pkg.dev/serverless-runtimes/google-22-full/runtimes/python312"
      # El modo preempaquetado no ejecuta pip install. Uvicorn se importa desde
      # vendor/ mediante Python, no como binario del PATH del runtime base.
      command = ["sh", "-c"]
      args    = ["python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT"]

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "256Mi"
        }
        cpu_idle = true
      }

      env {
        name  = "FIRESTORE_COLLECTION"
        value = var.firestore_collection
      }

      env {
        name  = "PYTHONPATH"
        value = "./vendor"
      }

      env {
        name  = "CORS_ORIGINS"
        value = local.cors_origins_csv
      }

      source_code {
        cloud_storage_source {
          bucket     = google_storage_bucket.source.name
          object     = google_storage_bucket_object.source.name
          generation = google_storage_bucket_object.source.generation
        }
      }
    }
  }

  depends_on = [google_project_iam_member.cloud_run_firestore_user]
}

# Es público solo para poder usarlo desde el frontend estático de la práctica.
resource "google_cloud_run_v2_service_iam_member" "public_invoker" {
  project  = var.project_id
  location = google_cloud_run_v2_service.api.location
  name     = google_cloud_run_v2_service.api.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
