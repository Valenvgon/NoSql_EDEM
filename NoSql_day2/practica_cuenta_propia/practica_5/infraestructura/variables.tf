variable "project_id" {
  type        = string
  description = "ID del proyecto Google Cloud con facturación activa."
}
variable "location" {
  type        = string
  description = "Ubicación común de bucket, dataset y conexión. Para el laboratorio se utiliza EU."
  default     = "EU"
}
variable "bucket_name" {
  type        = string
  description = "Nombre globalmente único del bucket."
}
variable "dataset_id" {
  type    = string
  default = "practica_5_rag"
}
variable "connection_id" {
  type    = string
  default = "practica_5_conexion"
}
