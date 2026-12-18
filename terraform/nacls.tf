# -----------------------------------------------------------------------------
# NACLs explicites (stateless) :
#   - publique : ALB 80/443 depuis Internet, retours éphémères, DNS VPC
#   - privée   : trafic applicatif interne uniquement (ALB -> EC2, EC2 -> RDS/EFS),
#                sorties HTTPS/HTTP via NAT, DNS VPC, retours éphémères
#
# Les Security Groups restent la première barrière (stateful, par SG source).
# Les NACL ajoutent une seconde couche de filtrage au niveau sous-réseau.
# -----------------------------------------------------------------------------
locals {
  public_nacl_ingress = [
    { rule_number = 100, protocol = "tcp", from_port = 80, to_port = 80, cidr_block = "0.0.0.0/0", description = "HTTP public vers ALB" },
    { rule_number = 110, protocol = "tcp", from_port = 443, to_port = 443, cidr_block = "0.0.0.0/0", description = "HTTPS public vers ALB" },
    { rule_number = 120, protocol = "tcp", from_port = 1024, to_port = 65535, cidr_block = "0.0.0.0/0", description = "Retours ephemeres clients, ALB et NAT" },
  ]

  public_nacl_egress = [
    { rule_number = 90, protocol = "udp", from_port = 53, to_port = 53, cidr_block = var.vpc_cidr, description = "DNS vers le resolver VPC" },
    { rule_number = 91, protocol = "tcp", from_port = 53, to_port = 53, cidr_block = var.vpc_cidr, description = "DNS TCP vers le resolver VPC" },
    { rule_number = 100, protocol = "tcp", from_port = 80, to_port = 80, cidr_block = "0.0.0.0/0", description = "ALB vers cibles et NAT HTTP" },
    { rule_number = 110, protocol = "tcp", from_port = 443, to_port = 443, cidr_block = "0.0.0.0/0", description = "NAT et ALB vers Internet HTTPS" },
    { rule_number = 120, protocol = "tcp", from_port = 1024, to_port = 65535, cidr_block = "0.0.0.0/0", description = "Retours ephemeres vers clients et Internet" },
  ]

  private_nacl_ingress = [
    { rule_number = 100, protocol = "tcp", from_port = 22, to_port = 22, cidr_block = var.vpc_cidr, description = "SSH optionnel (EIC/bastion) depuis le VPC" },
    { rule_number = 110, protocol = "tcp", from_port = 80, to_port = 80, cidr_block = var.vpc_cidr, description = "ALB vers instances applicatives" },
    { rule_number = 120, protocol = "tcp", from_port = 5432, to_port = 5432, cidr_block = var.vpc_cidr, description = "PostgreSQL applicatif et replication RDS" },
    { rule_number = 130, protocol = "tcp", from_port = 2049, to_port = 2049, cidr_block = var.vpc_cidr, description = "NFS vers EFS" },
    { rule_number = 140, protocol = "tcp", from_port = 1024, to_port = 65535, cidr_block = "0.0.0.0/0", description = "Retours ephemeres Internet via NAT (IP source=serveur), ALB, EFS et RDS" },
  ]

  private_nacl_egress = [
    { rule_number = 90, protocol = "udp", from_port = 53, to_port = 53, cidr_block = var.vpc_cidr, description = "DNS vers le resolver VPC" },
    { rule_number = 91, protocol = "tcp", from_port = 53, to_port = 53, cidr_block = var.vpc_cidr, description = "DNS TCP vers le resolver VPC" },
    { rule_number = 100, protocol = "tcp", from_port = 80, to_port = 80, cidr_block = "0.0.0.0/0", description = "HTTP sortant via NAT (paquets)" },
    { rule_number = 110, protocol = "tcp", from_port = 443, to_port = 443, cidr_block = "0.0.0.0/0", description = "HTTPS sortant via NAT (SSM, ECR, S3, mises a jour)" },
    { rule_number = 120, protocol = "tcp", from_port = 5432, to_port = 5432, cidr_block = var.vpc_cidr, description = "Instances vers RDS PostgreSQL" },
    { rule_number = 130, protocol = "tcp", from_port = 2049, to_port = 2049, cidr_block = var.vpc_cidr, description = "Instances vers EFS" },
    { rule_number = 140, protocol = "tcp", from_port = 1024, to_port = 65535, cidr_block = "0.0.0.0/0", description = "Retours ephemeres vers ALB et clients" },
  ]
}

# -----------------------------------------------------------------------------
# NACL publique
# -----------------------------------------------------------------------------
resource "aws_network_acl" "public" {
  vpc_id = aws_vpc.this.id

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-nacl-public"
    Tier = "public"
  })
}

resource "aws_network_acl_rule" "public_ingress" {
  for_each = { for r in local.public_nacl_ingress : tostring(r.rule_number) => r }

  network_acl_id = aws_network_acl.public.id
  rule_number    = each.value.rule_number
  egress         = false
  protocol       = each.value.protocol
  rule_action    = "allow"
  cidr_block     = each.value.cidr_block
  from_port      = each.value.from_port
  to_port        = each.value.to_port
}

resource "aws_network_acl_rule" "public_egress" {
  for_each = { for r in local.public_nacl_egress : tostring(r.rule_number) => r }

  network_acl_id = aws_network_acl.public.id
  rule_number    = each.value.rule_number
  egress         = true
  protocol       = each.value.protocol
  rule_action    = "allow"
  cidr_block     = each.value.cidr_block
  from_port      = each.value.from_port
  to_port        = each.value.to_port
}

resource "aws_network_acl_association" "public" {
  count = var.az_count

  network_acl_id = aws_network_acl.public.id
  subnet_id      = aws_subnet.public[count.index].id
}

# -----------------------------------------------------------------------------
# NACL privée (instances applicatives, RDS, EFS)
# -----------------------------------------------------------------------------
resource "aws_network_acl" "private" {
  vpc_id = aws_vpc.this.id

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-nacl-private"
    Tier = "private"
  })
}

resource "aws_network_acl_rule" "private_ingress" {
  for_each = { for r in local.private_nacl_ingress : tostring(r.rule_number) => r }

  network_acl_id = aws_network_acl.private.id
  rule_number    = each.value.rule_number
  egress         = false
  protocol       = each.value.protocol
  rule_action    = "allow"
  cidr_block     = each.value.cidr_block
  from_port      = each.value.from_port
  to_port        = each.value.to_port
}

resource "aws_network_acl_rule" "private_egress" {
  for_each = { for r in local.private_nacl_egress : tostring(r.rule_number) => r }

  network_acl_id = aws_network_acl.private.id
  rule_number    = each.value.rule_number
  egress         = true
  protocol       = each.value.protocol
  rule_action    = "allow"
  cidr_block     = each.value.cidr_block
  from_port      = each.value.from_port
  to_port        = each.value.to_port
}

resource "aws_network_acl_association" "private" {
  count = var.az_count

  network_acl_id = aws_network_acl.private.id
  subnet_id      = aws_subnet.private[count.index].id
}
