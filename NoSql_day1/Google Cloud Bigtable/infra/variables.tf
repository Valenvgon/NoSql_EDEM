variable "project_id" {
  description = "ID del proyecto de Google Cloud."
  type        = string
}

variable "instance_id" {
  description = "ID de la instancia Bigtable."
  type        = string
  default     = "sensores-lab"
}

variable "zone" {
  description = "Zona del clúster principal."
  type        = string
  default     = "europe-west1-b"
}

variable "enable_replica" {
  description = "Crea un segundo clúster facturable para demostrar replicación."
  type        = bool
  default     = false
}

variable "replica_zone" {
  description = "Zona distinta para la réplica."
  type        = string
  default     = "europe-west1-c"
}
