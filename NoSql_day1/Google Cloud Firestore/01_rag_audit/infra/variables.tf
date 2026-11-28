variable "project_id" {
  description = "ID del proyecto de Google Cloud dedicado a la práctica."
  type        = string
}

variable "location" {
  description = "Región de la base Firestore."
  type        = string
  default     = "europe-west1"
}
