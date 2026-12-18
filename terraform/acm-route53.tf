# -----------------------------------------------------------------------------
# Route 53 + ACM + HTTPS sur l'ALB
#
# Prérequis : acheter un domaine (Route 53 Registrar ou autre registrar) puis
# renseigner domain_name (+ hosted_zone_id ou create_hosted_zone) dans tfvars.
# Si domain_name est vide, ces ressources ne sont pas créées (mode HTTP simple).
# -----------------------------------------------------------------------------

# Zone hébergée créée par Terraform (si demandé et aucun hosted_zone_id fourni).
resource "aws_route53_zone" "this" {
  count = local.route53_enabled && var.hosted_zone_id == "" && var.create_hosted_zone ? 1 : 0

  name    = var.route53_zone_name != "" ? var.route53_zone_name : var.domain_name
  comment = "Zone publique pour ${local.name_prefix}"

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-zone"
  })
}

# Sinon, recherche d'une zone publique existante par son nom.
data "aws_route53_zone" "this" {
  count = local.route53_enabled && var.hosted_zone_id == "" && !var.create_hosted_zone ? 1 : 0

  name         = var.route53_zone_name != "" ? var.route53_zone_name : var.domain_name
  private_zone = false
}

# Certificat ACM dans la région de l'ALB (us-east-1), validé par DNS.
resource "aws_acm_certificate" "this" {
  count = local.route53_enabled ? 1 : 0

  domain_name       = var.domain_name
  validation_method = "DNS"

  lifecycle {
    create_before_destroy = true
  }

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-acm"
  })
}

resource "aws_route53_record" "cert_validation" {
  for_each = local.route53_enabled ? {
    for dvo in aws_acm_certificate.this[0].domain_validation_options : dvo.domain_name => {
      name   = dvo.resource_record_name
      record = dvo.resource_record_value
      type   = dvo.resource_record_type
    }
  } : {}

  allow_overwrite = true
  name            = each.value.name
  records         = [each.value.record]
  ttl             = 60
  type            = each.value.type
  zone_id         = local.route53_zone_id
}

resource "aws_acm_certificate_validation" "this" {
  count = local.route53_enabled ? 1 : 0

  certificate_arn         = aws_acm_certificate.this[0].arn
  validation_record_fqdns = [for record in aws_route53_record.cert_validation : record.fqdn]

  timeouts {
    create = "15m"
  }
}

# Enregistrement Alias A : domaine -> ALB. evaluate_target_health = true
# délègue à Route 53 l'évaluation de la santé des cibles de l'ALB.
resource "aws_route53_record" "app_alias" {
  count = local.route53_enabled ? 1 : 0

  zone_id         = local.route53_zone_id
  name            = var.domain_name
  type            = "A"
  allow_overwrite = true

  alias {
    name                   = aws_lb.this.dns_name
    zone_id                = aws_lb.this.zone_id
    evaluate_target_health = true
  }
}

# Health check HTTPS dédié (supervision DNS) + alarme CloudWatch associée.
# Note : un alias vers un ALB utilise déjà EvaluateTargetHealth ; ce health
# check mesure la disponibilité bout-en-bout du domaine et déclenche une alerte.
resource "aws_route53_health_check" "app" {
  count = local.route53_enabled && var.enable_route53_health_check ? 1 : 0

  fqdn              = var.domain_name
  port              = 443
  type              = "HTTPS"
  resource_path     = var.health_check_path
  failure_threshold = 3
  request_interval  = 30
  measure_latency   = true

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-health-check"
  })

  depends_on = [aws_lb_listener.https]
}
