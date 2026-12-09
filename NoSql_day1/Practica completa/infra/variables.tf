variable "project_id" {
  description = "ID del proyecto de Google Cloud dedicado al laboratorio."
  type        = string
}

variable "region" {
  description = "Región de Cloud Run y del bucket privado de código fuente."
  type        = string
  default     = "europe-west1"
}

variable "firestore_location" {
  description = "Ubicación permanente de la base Firestore Native Mode."
  type        = string
  default     = "europe-west1"
}

variable "website_bucket" {
  description = "Nombre globalmente único del bucket público del frontend."
  type        = string
}

variable "website_bucket_location" {
  description = "Ubicación del bucket web; por ejemplo, EU o europe-west1."
  type        = string
  default     = "EU"
}

variable "source_bucket" {
  description = "Nombre globalmente único del bucket privado que recibe el código de la API. Debe estar en la misma región que Cloud Run."
  type        = string
}

variable "service_name" {
  description = "Nombre del servicio Cloud Run."
  type        = string
  default     = "edem-nosql-api"
}

variable "service_account_name" {
  description = "ID de la cuenta de servicio dedicada a Cloud Run."
  type        = string
  default     = "edem-nosql-run"
}

variable "firestore_collection" {
  description = "Colección Firestore utilizada por la API."
  type        = string
  default     = "messages"
}

variable "cors_origins" {
  description = "Orígenes de navegador permitidos por la API pública."
  type        = list(string)
  default = [
    "https://storage.googleapis.com",
  ]
}
