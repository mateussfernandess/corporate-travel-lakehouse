terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

variable "project_id" {
  type        = string
  description = "Projeto de destino (sem valor padrão de propósito)."
}

variable "location" {
  type    = string
  default = "US"
}

provider "google" {
  project = var.project_id
}

resource "google_bigquery_dataset" "layer" {
  for_each   = toset(["bronze_travel", "silver_travel", "gold_analytics"])
  dataset_id = each.value
  location   = var.location
}
