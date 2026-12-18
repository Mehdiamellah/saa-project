variable "aws_region" {
  description = "Région AWS où déployer l'infrastructure."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Nom court du projet, utilisé comme préfixe de nommage."
  type        = string
  default     = "saa-webapp"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,20}$", var.project_name))
    error_message = "project_name doit contenir entre 3 et 20 caractères (minuscules, chiffres, tirets)."
  }
}

variable "environment" {
  description = "Environnement de déploiement."
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment doit être dev, staging ou prod."
  }
}

variable "vpc_cidr" {
  description = "Bloc CIDR du VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "az_count" {
  description = "Nombre de zones de disponibilité utilisées (2 ou 3)."
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 2 && var.az_count <= 3
    error_message = "az_count doit valoir 2 ou 3."
  }
}

variable "public_subnet_cidrs" {
  description = "CIDR des sous-réseaux publics (un par AZ)."
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
}

variable "private_subnet_cidrs" {
  description = "CIDR des sous-réseaux privés (un par AZ)."
  type        = list(string)
  default     = ["10.0.11.0/24", "10.0.12.0/24", "10.0.13.0/24"]
}

variable "single_nat_gateway" {
  description = "Utiliser un seul NAT Gateway (économie) au lieu d'un par AZ (haute disponibilité)."
  type        = bool
  default     = false
}

variable "enable_bastion" {
  description = "Bastion SSH optionnel. false par defaut : l'acces d'exploitation passe par SSM Session Manager, sans port 22 ni cle."
  type        = bool
  default     = false
}

variable "enable_eic_endpoint" {
  description = "EC2 Instance Connect Endpoint : SSH sans cle. Non utilise par defaut (cout ≈ 0,10 $/h par endpoint)."
  type        = bool
  default     = false
}

variable "admin_cidr" {
  description = "CIDR autorise en SSH sur le bastion. Ignore si enable_bastion = false (cas par defaut : SSM)."
  type        = string
  default     = ""

  validation {
    condition     = var.admin_cidr == "" || can(cidrhost(var.admin_cidr, 0))
    error_message = "admin_cidr doit être un CIDR valide, par exemple 203.0.113.10/32."
  }
}

variable "key_name" {
  description = "Paire de cles EC2 existante, utilisee seulement par le bastion optionnel. Vide = aucun SSH."
  type        = string
  default     = ""
}

variable "instance_type" {
  description = "Type d'instance EC2 pour les serveurs web."
  type        = string
  default     = "t3.micro"
}

variable "asg_min_size" {
  description = "Taille minimale de l'Auto Scaling Group."
  type        = number
  default     = 2
}

variable "asg_desired_capacity" {
  description = "Capacité désirée de l'Auto Scaling Group."
  type        = number
  default     = 2
}

variable "asg_max_size" {
  description = "Taille maximale de l'Auto Scaling Group."
  type        = number
  default     = 4
}

variable "web_port" {
  description = "Port HTTP exposé par nginx sur les instances et ciblé par l'ALB."
  type        = number
  default     = 80
}

variable "frontend_host_port" {
  description = "Port loopback de l'hôte sur lequel le conteneur frontend est publié (nginx de l'hôte fait le proxy)."
  type        = number
  default     = 8080
}

variable "frontend_image" {
  description = "Image Docker du frontend, qui écoute sur le port 80. Vide = page de démonstration statique, sans conteneur."
  type        = string
  default     = ""
}

variable "backend_image" {
  description = "Image Docker du backend, qui écoute sur le port 3000. Vide = aucun conteneur backend démarré."
  type        = string
  default     = ""
}

variable "backend_env" {
  description = "Variables d'environnement non sensibles du conteneur backend (NODE_ENV, PORT...). Elles finissent dans le user_data et dans le state : les secrets (DATABASE_URL, JWT_SECRET) sont lus dans SSM au demarrage, pas ici."
  type        = map(string)
  default     = {}
}

variable "health_check_path" {
  description = "Chemin de health check de l'ALB. Doit prouver l'application, pas seulement le serveur web."
  type        = string
  default     = "/health"
}

variable "certificate_arn" {
  description = "ARN d'un certificat ACM existant (us-east-1) pour HTTPS sur l'ALB. Vide = utiliser domain_name (ACM + Route 53) ou HTTP uniquement."
  type        = string
  default     = ""
}

# -----------------------------------------------------------------------------
# Domaine, Route 53, ACM et HTTPS
# -----------------------------------------------------------------------------
variable "domain_name" {
  description = "Nom de domaine complet de l'application (ex: app.mondomaine.tld). Vide = pas de Route 53 ni d'ACM ni de HTTPS."
  type        = string
  default     = ""

  validation {
    condition     = var.domain_name == "" || can(regex("^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$", var.domain_name))
    error_message = "domain_name doit être un FQDN en minuscules, par exemple app.mondomaine.tld."
  }
}

variable "hosted_zone_id" {
  description = "ID d'une zone hébergée publique Route 53 existante (Z...). Vide = recherche par route53_zone_name/domain_name ou création si create_hosted_zone = true."
  type        = string
  default     = ""
}

variable "route53_zone_name" {
  description = "Nom de la zone hébergée à rechercher/créer (ex: mondomaine.tld) quand domain_name est un sous-domaine."
  type        = string
  default     = ""
}

variable "create_hosted_zone" {
  description = "Créer une nouvelle zone hébergée publique Route 53 si hosted_zone_id est vide (à utiliser si le domaine n'a pas encore de zone)."
  type        = bool
  default     = false
}

variable "enable_route53_health_check" {
  description = "Créer un health check Route 53 HTTPS sur le domaine et une alarme CloudWatch associée."
  type        = bool
  default     = true
}

# -----------------------------------------------------------------------------
# RDS PostgreSQL Multi-AZ
# -----------------------------------------------------------------------------
variable "db_instance_class" {
  description = "Classe d'instance RDS PostgreSQL (Multi-AZ = deux instances facturées)."
  type        = string
  default     = "db.t3.micro"
}

variable "db_engine_version" {
  description = "Version majeure PostgreSQL pour RDS."
  type        = string
  default     = "16"
}

variable "db_name" {
  description = "Nom de la base PostgreSQL créée au démarrage."
  type        = string
  default     = "appdb"
}

variable "db_username" {
  description = "Utilisateur maître PostgreSQL (géré dans SSM SecureString, jamais dans tfvars)."
  type        = string
  default     = "appadmin"
}

variable "db_port" {
  description = "Port PostgreSQL."
  type        = number
  default     = 5432
}

variable "db_allocated_storage" {
  description = "Stockage RDS alloué en Go."
  type        = number
  default     = 20
}

variable "db_max_allocated_storage" {
  description = "Stockage RDS maximum en Go pour l'autoscaling du stockage (0 = désactivé)."
  type        = number
  default     = 100
}

variable "db_backup_retention_period" {
  description = "Rétention des sauvegardes automatiques RDS en jours (0 à 35). 1 = maximum du plan AWS Free ; 7+ conseillé en plan Paid."
  type        = number
  default     = 1
}

variable "db_deletion_protection" {
  description = "Protection contre la suppression de l'instance RDS (à activer en production)."
  type        = bool
  default     = false
}

variable "db_skip_final_snapshot" {
  description = "Ne pas créer de snapshot final à la suppression RDS (pratique pour un lab)."
  type        = bool
  default     = true
}

variable "enable_cloudfront" {
  description = "Créer une distribution CloudFront devant le bucket S3."
  type        = bool
  default     = true
}

variable "cloudfront_price_class" {
  description = "Classe de prix CloudFront."
  type        = string
  default     = "PriceClass_100"
}

variable "s3_cors_allowed_origins" {
  description = "Origines autorisées pour les uploads navigateur vers S3."
  type        = list(string)
  default     = ["*"]
}

variable "s3_force_destroy" {
  description = "Autoriser la suppression du bucket S3 même s'il contient des objets (pratique pour un lab)."
  type        = bool
  default     = true
}

variable "enable_ecr" {
  description = "Créer un dépôt ECR pour l'image de l'application."
  type        = bool
  default     = true
}

variable "enable_efs_backup" {
  description = "Activer les sauvegardes automatiques EFS (AWS Backup)."
  type        = bool
  default     = false
}

variable "enable_deletion_protection" {
  description = "Protection contre la suppression de l'ALB."
  type        = bool
  default     = false
}

variable "alarm_email" {
  description = "Adresse e-mail pour les alertes CloudWatch (vide = pas de SNS)."
  type        = string
  default     = ""
}

variable "tags" {
  description = "Tags supplémentaires à appliquer aux ressources."
  type        = map(string)
  default     = {}
}
