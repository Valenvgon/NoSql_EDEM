variable "project_id" {
  description = "ID del proyecto que contiene Firestore."
  type        = string
}

variable "location" {
  description = "Ubicación permanente de la base Firestore Native Mode."
  type        = string
}

variable "collection_name" {
  description = "Colección que utiliza la aplicación."
  type        = string
}
