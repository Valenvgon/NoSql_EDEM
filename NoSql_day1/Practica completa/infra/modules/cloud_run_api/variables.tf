variable "project_id" {
  description = "ID del proyecto de Google Cloud."
  type        = string
}

variable "region" {
  description = "Región de Cloud Run y del bucket privado de código."
  type        = string
}

variable "service_name" {
  description = "Nombre del servicio Cloud Run."
  type        = string
}

variable "service_account_name" {
  description = "ID de la cuenta de servicio dedicada al backend."
  type        = string
}

variable "source_bucket" {
  description = "Nombre globalmente único del bucket privado de código fuente."
  type        = string
}

variable "backend_source_dir" {
  description = "Ruta local al directorio backend que se empaqueta para Cloud Run."
  type        = string
}

variable "firestore_collection" {
  description = "Colección Firestore que utilizará la API."
  type        = string
}

variable "cors_origins" {
  description = "Lista de orígenes HTTP permitidos por CORS."
  type        = list(string)
}
