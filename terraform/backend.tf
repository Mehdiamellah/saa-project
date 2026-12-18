# -----------------------------------------------------------------------------
# Backend distant : le state Terraform vit dans S3, pas sur un poste.
#
# Cle dediee au projet SAA-C03 : ne jamais reutiliser la cle de l'ancien
# projet (webapp-ha/dev/...), sous peine de reprendre/modifier son state.
#
# Creation du bucket (une seule fois, s'il n'existe pas deja) :
#   .\scripts\bootstrap-state.ps1
# Puis :
#   cd terraform
#   terraform init -migrate-state
# -----------------------------------------------------------------------------
terraform {
  backend "s3" {
    bucket = "webapp-ha-tfstate-mehdiamellah"
    key    = "saa-project/dev/terraform.tfstate"
    region = "us-east-1"

    encrypt = true

    # Verrouillage natif S3 (Terraform >= 1.10) : plus besoin de DynamoDB.
    use_lockfile = true
  }
}
