# -----------------------------------------------------------------------------
# RDS PostgreSQL Multi-AZ
#
# Remplace la base Neon externe : l'instance primaire et le standby sont dans
# deux sous-réseaux privés distincts (bascule automatique en cas de panne AZ).
# Le mot de passe est généré par Terraform puis stocké uniquement dans SSM
# Parameter Store en SecureString (jamais dans tfvars, jamais en clair dans git).
# -----------------------------------------------------------------------------
resource "random_password" "db" {
  length  = 32
  special = false
}

resource "random_password" "jwt" {
  length  = 64
  special = false
}

resource "aws_db_subnet_group" "this" {
  name        = "${local.name_prefix}-db-subnets"
  description = "Sous-reseaux prives pour RDS PostgreSQL Multi-AZ"
  subnet_ids  = aws_subnet.private[*].id

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-db-subnets"
  })
}

resource "aws_db_instance" "this" {
  identifier = "${local.name_prefix}-pg"

  engine         = "postgres"
  engine_version = var.db_engine_version
  instance_class = var.db_instance_class
  port           = var.db_port

  db_name  = var.db_name
  username = var.db_username
  password = random_password.db.result

  allocated_storage     = var.db_allocated_storage
  max_allocated_storage = var.db_max_allocated_storage
  storage_type          = "gp3"
  storage_encrypted     = true

  db_subnet_group_name   = aws_db_subnet_group.this.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  publicly_accessible    = false

  # Haute disponibilité : instance primaire + standby synchronisée dans une
  # autre AZ, avec bascule automatique.
  multi_az = true

  backup_retention_period    = var.db_backup_retention_period
  backup_window              = "03:00-04:00"
  maintenance_window         = "sun:04:00-sun:05:00"
  auto_minor_version_upgrade = true
  apply_immediately          = true
  copy_tags_to_snapshot      = true

  enabled_cloudwatch_logs_exports = ["postgresql", "upgrade"]

  deletion_protection       = var.db_deletion_protection
  skip_final_snapshot       = var.db_skip_final_snapshot
  final_snapshot_identifier = var.db_skip_final_snapshot ? null : "${local.name_prefix}-pg-final"

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-pg"
    Tier = "database"
  })
}

# -----------------------------------------------------------------------------
# Secrets applicatifs dans SSM Parameter Store (SecureString)
#
# Les noms correspondent à ceux lus par user_data/app-bootstrap.sh.tpl :
#   /<project>/<env>/database-url
#   /<project>/<env>/jwt-secret
# -----------------------------------------------------------------------------
resource "aws_ssm_parameter" "db_password" {
  name        = "/${var.project_name}/${var.environment}/db-password"
  description = "Mot de passe maitre RDS PostgreSQL (genere par Terraform)"
  type        = "SecureString"
  value       = random_password.db.result

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-ssm-db-password"
  })
}

resource "aws_ssm_parameter" "jwt_secret" {
  name        = "/${var.project_name}/${var.environment}/jwt-secret"
  description = "Secret de signature JWT de l'application"
  type        = "SecureString"
  value       = random_password.jwt.result

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-ssm-jwt-secret"
  })
}

resource "aws_ssm_parameter" "database_url" {
  name        = "/${var.project_name}/${var.environment}/database-url"
  description = "Chaine de connexion PostgreSQL vers RDS Multi-AZ"
  type        = "SecureString"
  value       = "postgresql://${var.db_username}:${random_password.db.result}@${aws_db_instance.this.address}:${var.db_port}/${var.db_name}?sslmode=require"

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-ssm-database-url"
  })

  depends_on = [aws_db_instance.this]
}
