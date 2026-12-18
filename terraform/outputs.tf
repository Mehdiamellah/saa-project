output "aws_region" {
  description = "Région AWS déployée."
  value       = var.aws_region
}

output "vpc_id" {
  description = "ID du VPC."
  value       = aws_vpc.this.id
}

output "public_subnet_ids" {
  description = "IDs des sous-réseaux publics (ALB, NAT)."
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "IDs des sous-réseaux privés (instances applicatives, EFS, RDS)."
  value       = aws_subnet.private[*].id
}

output "alb_dns_name" {
  description = "Nom DNS public de l'Application Load Balancer."
  value       = aws_lb.this.dns_name
}

output "app_url" {
  description = "URL d'accès à l'application (domaine HTTPS si configuré, sinon ALB)."
  value       = local.https_enabled ? "https://${var.domain_name != "" ? var.domain_name : aws_lb.this.dns_name}" : "http://${aws_lb.this.dns_name}"
}

output "domain_name" {
  description = "Nom de domaine configuré (vide si Route 53 désactivé)."
  value       = var.domain_name
}

output "alb_https_enabled" {
  description = "Indique si l'écouteur HTTPS de l'ALB est actif."
  value       = local.https_enabled
}

output "route53_zone_id" {
  description = "ID de la zone hébergée Route 53 utilisée (vide si Route 53 désactivé)."
  value       = local.route53_zone_id
}

output "route53_name_servers" {
  description = "Serveurs de noms de la zone Route 53 créée par Terraform (vide si zone existante)."
  value       = try(aws_route53_zone.this[0].name_servers, [])
}

output "waf_web_acl_arn" {
  description = "ARN du Web ACL AWS WAF associé à l'ALB."
  value       = aws_wafv2_web_acl.this.arn
}

output "waf_web_acl_name" {
  description = "Nom du Web ACL AWS WAF."
  value       = aws_wafv2_web_acl.this.name
}

output "rds_instance_identifier" {
  description = "Identifiant de l'instance RDS PostgreSQL."
  value       = aws_db_instance.this.identifier
}

output "rds_endpoint" {
  description = "Endpoint (host:port) de l'instance RDS PostgreSQL Multi-AZ."
  value       = aws_db_instance.this.endpoint
}

output "rds_address" {
  description = "Nom DNS de l'instance RDS PostgreSQL."
  value       = aws_db_instance.this.address
}

output "rds_database_name" {
  description = "Nom de la base PostgreSQL."
  value       = aws_db_instance.this.db_name
}

output "rds_multi_az" {
  description = "Confirme que RDS est déployé en Multi-AZ."
  value       = aws_db_instance.this.multi_az
}

output "db_password_ssm_parameter" {
  description = "Nom du paramètre SSM SecureString contenant le mot de passe RDS (valeur jamais affichée)."
  value       = aws_ssm_parameter.db_password.name
}

output "database_url_ssm_parameter" {
  description = "Nom du paramètre SSM SecureString contenant la DATABASE_URL PostgreSQL (valeur jamais affichée)."
  value       = aws_ssm_parameter.database_url.name
}

output "jwt_secret_ssm_parameter" {
  description = "Nom du paramètre SSM SecureString contenant le secret JWT."
  value       = aws_ssm_parameter.jwt_secret.name
}

output "ssm_parameter_prefix" {
  description = "Préfixe des paramètres SSM du projet."
  value       = "/${var.project_name}/${var.environment}"
}

output "cloudfront_domain_name" {
  description = "Nom de domaine CloudFront pour les assets S3."
  value       = try(aws_cloudfront_distribution.this[0].domain_name, "")
}

output "s3_bucket_name" {
  description = "Nom du bucket S3 des assets."
  value       = aws_s3_bucket.assets.bucket
}

output "efs_file_system_id" {
  description = "ID du système de fichiers EFS."
  value       = aws_efs_file_system.this.id
}

output "efs_access_point_id" {
  description = "ID du point d'accès EFS utilisé par l'application."
  value       = aws_efs_access_point.app.id
}

output "autoscaling_group_name" {
  description = "Nom de l'Auto Scaling Group."
  value       = aws_autoscaling_group.app.name
}

output "launch_template_id" {
  description = "ID du Launch Template."
  value       = aws_launch_template.app.id
}

output "bastion_instance_id" {
  description = "ID de l'instance bastion (vide si désactivé)."
  value       = try(aws_instance.bastion[0].id, "")
}

output "eic_endpoint_id" {
  description = "ID de l'EC2 Instance Connect Endpoint (vide si désactivé)."
  value       = try(aws_ec2_instance_connect_endpoint.this[0].id, "")
}

output "ssm_connect_command" {
  description = "Commande à lancer pour ouvrir une session SSM sur une instance de l'ASG (choix interactif)."
  value       = ".\\scripts\\ssm-connect.ps1"
}

output "ssm_start_session_command" {
  description = "Modèle de commande SSM. Remplacer <INSTANCE_ID> par un ID d'instance de l'ASG."
  value       = "aws ssm start-session --target <INSTANCE_ID> --region ${var.aws_region}"
}

output "ecr_repository_urls" {
  description = "URL des dépôts ECR, indexées par nom : frontend, backend (vide si ECR désactivé)."
  value       = { for name, repo in aws_ecr_repository.app : name => repo.repository_url }
}

output "cloudwatch_dashboard_url" {
  description = "URL du dashboard CloudWatch."
  value       = "https://${var.aws_region}.console.aws.amazon.com/cloudwatch/home?region=${var.aws_region}#dashboards:name=${aws_cloudwatch_dashboard.this.dashboard_name}"
}

output "alerts_topic_arn" {
  description = "ARN du topic SNS d'alertes (vide si pas d'e-mail)."
  value       = try(aws_sns_topic.alerts[0].arn, "")
}
