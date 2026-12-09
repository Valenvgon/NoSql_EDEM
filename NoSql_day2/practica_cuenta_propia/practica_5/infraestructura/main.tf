module "servicios" {
  source     = "./modules/servicios"
  project_id = var.project_id
}
module "almacenamiento" {
  source      = "./modules/almacenamiento"
  project_id  = var.project_id
  bucket_name = var.bucket_name
  location    = var.location
  depends_on  = [module.servicios]
}
module "bigquery" {
  source        = "./modules/bigquery"
  project_id    = var.project_id
  dataset_id    = var.dataset_id
  connection_id = var.connection_id
  location      = var.location
  bucket_name   = module.almacenamiento.bucket_name
  depends_on    = [module.servicios]
}
