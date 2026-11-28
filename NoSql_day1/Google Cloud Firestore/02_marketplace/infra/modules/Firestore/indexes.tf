resource "google_firestore_index" "indexes" {
  for_each   = var.indexes
  project    = var.project_id
  database   = google_firestore_database.lab.name
  collection = each.value.collection

  dynamic "fields" {
    for_each = each.value.fields
    content {
      field_path = fields.value.field_path
      order      = fields.value.order
    }
  }
}
