resource "google_project_service" "firestore" {
  project            = var.project_id
  service            = "firestore.googleapis.com"
  disable_on_destroy = false
}
moved {
  from = google_firestore_index.products
  to   = module.firestore.google_firestore_index.indexes["products"]
}

moved {
  from = google_firestore_index.buyer_orders
  to   = module.firestore.google_firestore_index.indexes["buyer_orders"]
}

moved {
  from = google_firestore_index.order_status
  to   = module.firestore.google_firestore_index.indexes["order_status"]
}

module "firestore" {
  source     = "./modules/Firestore"
  project_id = var.project_id
  location   = var.location
  name       = "marketplace-lab"
  indexes = {
    products = {
      collection = "products"
      fields = [
        { field_path = "active", order = "ASCENDING" },
        { field_path = "category", order = "ASCENDING" },
        { field_path = "price_cents", order = "ASCENDING" },
      ]
    }
    buyer_orders = {
      collection = "orders"
      fields = [
        { field_path = "buyer_email", order = "ASCENDING" },
        { field_path = "created_at", order = "DESCENDING" },
      ]
    }
    order_status = {
      collection = "orders"
      fields = [
        { field_path = "status", order = "ASCENDING" },
        { field_path = "updated_at", order = "ASCENDING" },
      ]
    }
  }
  depends_on = [google_project_service.firestore]
}

output "database_id" {
  value = module.firestore.database_id
}
