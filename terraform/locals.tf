locals {
  name_prefix = "${var.project_name}-${var.environment}"

  azs = slice(data.aws_availability_zones.available.names, 0, var.az_count)

  nat_gateway_count = var.single_nat_gateway ? 1 : var.az_count

  common_tags = merge(
    {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "Terraform"
      Owner       = "etudiant"
    },
    var.tags
  )

  ecr_registry = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com"

  # HTTPS / domaine : active Route 53 + ACM des qu'un domain_name est fourni.
  route53_enabled = var.domain_name != ""
  https_enabled   = var.certificate_arn != "" || local.route53_enabled

  # Certificat utilise par l'ALB : ARN fourni manuellement, sinon certificat ACM valide.
  alb_certificate_arn = var.certificate_arn != "" ? var.certificate_arn : try(aws_acm_certificate_validation.this[0].certificate_arn, "")

  # Zone publique : ID fourni, sinon zone creee, sinon recherche par nom.
  route53_zone_id = var.hosted_zone_id != "" ? var.hosted_zone_id : try(aws_route53_zone.this[0].zone_id, try(data.aws_route53_zone.this[0].zone_id, ""))
}
