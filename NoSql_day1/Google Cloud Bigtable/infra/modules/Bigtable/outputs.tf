output "instance_id" {
  value = google_bigtable_instance.sensors.name
}
output "table_id" {
  value = google_bigtable_table.readings.name
}
output "profiles" {
  value = var.enable_replica ? ["primary", "replica"] : ["primary"]
}
