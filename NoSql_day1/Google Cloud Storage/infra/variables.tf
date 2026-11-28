variable "project_id" {
  description = "ID del proyecto de Google Cloud donde se creará el bucket."
  type        = string
}

variable "bucket_name" {
  description = "Nombre del bucket, único en todo Google Cloud."
  type        = string
}

variable "location" {
  description = "Ubicación del bucket de Cloud Storage."
  type        = string
  default     = "EU"
}
