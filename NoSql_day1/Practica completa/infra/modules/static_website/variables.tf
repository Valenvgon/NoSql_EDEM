variable "project_id" {
  description = "ID del proyecto donde se crea el bucket web."
  type        = string
}

variable "bucket_name" {
  description = "Nombre globalmente único del bucket público del frontend."
  type        = string
}

variable "bucket_location" {
  description = "Ubicación del bucket web."
  type        = string
}

variable "frontend_source_dir" {
  description = "Ruta local al directorio frontend que se publica."
  type        = string
}

variable "api_url" {
  description = "URL pública de Cloud Run que se escribe en config.js."
  type        = string
}
