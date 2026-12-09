# Este archivo es el mapa de la infraestructura. Cada módulo representa un
# bloque que se explica de forma independiente durante la práctica.
locals {
  required_services = toset([
    "firestore.googleapis.com",
    "iam.googleapis.com",
    "run.googleapis.com",
    "storage.googleapis.com",
  ])
}

# 1. APIs: primero se habilitan los servicios de Google Cloud necesarios.
module "project_services" {
  source = "./modules/project_services"

  project_id = var.project_id
  services   = local.required_services
}

# 2. Datos: Firestore y el índice que utiliza la consulta filtrada.
module "firestore" {
  source = "./modules/firestore"

  project_id      = var.project_id
  location        = var.firestore_location
  collection_name = var.firestore_collection

  depends_on = [module.project_services]
}

# 3. Backend: código Python, identidad dedicada, permisos mínimos y Cloud Run.
module "cloud_run_api" {
  source = "./modules/cloud_run_api"

  providers = {
    google      = google
    google-beta = google-beta
    archive     = archive
  }

  project_id           = var.project_id
  region               = var.region
  service_name         = var.service_name
  service_account_name = var.service_account_name
  source_bucket        = var.source_bucket
  # Terraform se ejecuta desde infra/, mientras que la aplicación vive en la
  # raíz del repositorio. abspath evita depender del directorio desde el que
  # se haya invocado el comando.
  backend_source_dir   = abspath("${path.root}/../backend")
  firestore_collection = var.firestore_collection
  cors_origins         = var.cors_origins

  depends_on = [module.project_services, module.firestore]
}

# 4. Frontend: bucket web público y config.js con la URL de la API ya creada.
module "static_website" {
  source = "./modules/static_website"

  project_id          = var.project_id
  bucket_name         = var.website_bucket
  bucket_location     = var.website_bucket_location
  frontend_source_dir = abspath("${path.root}/../frontend")
  api_url             = module.cloud_run_api.url

  depends_on = [module.project_services, module.cloud_run_api]
}
