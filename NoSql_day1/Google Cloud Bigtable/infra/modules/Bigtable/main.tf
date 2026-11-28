resource "google_bigtable_instance" "sensors" {
  project             = var.project_id
  name                = var.instance_id
  deletion_protection = false # Práctica temporal: destroy elimina todos los datos.

  cluster {
    cluster_id   = "sensores-primary"
    zone         = var.zone
    num_nodes    = 1
    storage_type = "SSD"
  }

  dynamic "cluster" {
    for_each = var.enable_replica ? [1] : []
    content {
      cluster_id   = "sensores-replica"
      zone         = var.replica_zone
      num_nodes    = 1
      storage_type = "SSD"
    }
  }

  lifecycle {
    precondition {
      condition     = !var.enable_replica || var.zone != var.replica_zone
      error_message = "La réplica debe estar en una zona distinta del clúster principal."
    }
  }
}

resource "google_bigtable_table" "readings" {
  project       = var.project_id
  name          = "lecturas"
  instance_name = google_bigtable_instance.sensors.name

  column_family {
    family = "datos"
  }
}

# Dos perfiles explícitos permiten observar la misma tabla desde cada clúster.
resource "google_bigtable_app_profile" "primary" {
  project         = var.project_id
  instance        = google_bigtable_instance.sensors.name
  app_profile_id  = "primary"
  ignore_warnings = true

  single_cluster_routing {
    cluster_id = "sensores-primary"
  }
}

resource "google_bigtable_app_profile" "replica" {
  count           = var.enable_replica ? 1 : 0
  project         = var.project_id
  instance        = google_bigtable_instance.sensors.name
  app_profile_id  = "replica"
  ignore_warnings = true

  single_cluster_routing {
    cluster_id = "sensores-replica"
  }
}
