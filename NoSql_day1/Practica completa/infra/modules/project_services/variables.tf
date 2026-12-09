variable "project_id" {
  description = "ID del proyecto donde se habilitan los servicios."
  type        = string
}

variable "services" {
  description = "Conjunto de APIs de Google Cloud necesarias para el laboratorio."
  type        = set(string)
}
