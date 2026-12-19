"""
Genere docs/architecture.png : schema d'architecture AWS du projet SAA-C03.

Style AWS Architecture Icons (icones officielles dans docs/icons/aws/), flux
numerotes et regroupements VPC / AZ / sous-reseaux / services manages.

Usage :
    python docs/generate_architecture.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle

# -----------------------------------------------------------------------------
# Palette AWS-inspired
# -----------------------------------------------------------------------------
NAVY = "#232F3E"
INK = "#3B4A5A"
MUTED = "#6B7C8F"
ORANGE = "#ED7100"
BLUE = "#147EBA"
LIGHT_BLUE = "#EAF6FC"
GREEN = "#3F8624"
LIGHT_GREEN = "#EEF8EC"
PURPLE = "#7D3F98"
LIGHT_PURPLE = "#F5EEFA"
RED = "#D13212"
LIGHT_RED = "#FDEDEA"
ROSE = "#B8375A"
LIGHT_ROSE = "#FDF1EE"
YELLOW = "#FFF7E6"
YELLOW_EDGE = "#D98B00"
WHITE = "#FFFFFF"
BORDER = "#D5DCE3"
CARD_SHADOW = "#B8C4CF"

ICON_DIR = Path(__file__).resolve().parent / "icons" / "aws"

# -----------------------------------------------------------------------------
# Figure (16:9)
# -----------------------------------------------------------------------------
W, H = 168.0, 94.5
fig = plt.figure(figsize=(16.8, 9.45), dpi=160)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.set_autoscale_on(False)
ax.axis("off")
fig.patch.set_facecolor(WHITE)


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def rrect(x, y, w, h, fc=WHITE, ec=BORDER, lw=1.0, radius=0.8, ls="-",
          z=2, alpha=1.0):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
        alpha=alpha, zorder=z,
    )
    ax.add_patch(p)
    return p


def card(x, y, w, h, fc=WHITE, ec=BORDER, lw=1.0, radius=0.75, z=4):
    rrect(x + 0.22, y - 0.22, w, h, fc=CARD_SHADOW, ec="none", lw=0,
          radius=radius, z=z - 1, alpha=0.28)
    rrect(x, y, w, h, fc=fc, ec=ec, lw=lw, radius=radius, z=z)


def icon(name, cx, cy, size, z=8):
    img = plt.imread(str(ICON_DIR / name))
    half = size / 2.0
    ax.imshow(img, extent=(cx - half, cx + half, cy - half, cy + half),
              zorder=z, interpolation="lanczos", aspect="auto")


def txt(x, y, s, size=8, weight="normal", color=INK, ha="center", va="center",
        z=9, linespacing=1.15, bbox=None, style="normal"):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha,
            va=va, zorder=z, linespacing=linespacing, bbox=bbox, style=style)


def arrow(x1, y1, x2, y2, color=NAVY, lw=1.5, ls="-", style="-|>",
          rad=0.0, z=7, ms=11, shrinkA=1, shrinkB=1):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle=style, mutation_scale=ms,
        linewidth=lw, color=color, linestyle=ls,
        connectionstyle=f"arc3,rad={rad}", zorder=z,
        shrinkA=shrinkA, shrinkB=shrinkB,
    ))


def step(x, y, label, color=NAVY, r=0.88, size=7.8, z=12):
    ax.add_patch(Circle((x, y), r, facecolor=WHITE, edgecolor=color,
                        linewidth=1.35, zorder=z))
    ax.text(x, y, label, ha="center", va="center", fontsize=size,
            fontweight="bold", color=color, zorder=z + 1)


def pill(x, y, s, color=NAVY, size=6.1, bg=WHITE, weight="bold", z=11):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha="center",
            va="center", zorder=z,
            bbox=dict(boxstyle="round,pad=0.16", facecolor=bg, edgecolor="none"))


def vcard(x, y, w, h, icon_name, title, body="", ec=BLUE, fc=WHITE,
          icon_size=5.4, title_size=8.0, body_size=6.0, body_color=INK,
          title_dy=None, body_dy=None, z=5):
    card(x, y, w, h, fc=fc, ec=ec, lw=1.15, z=z)
    if title_dy is None:
        icon_cy = y + h - 0.75 - icon_size / 2.0
        title_y = y + h - 0.75 - icon_size - 1.15
    else:
        icon_cy = y + h - 0.75 - icon_size / 2.0
        title_y = y + title_dy
    icon(icon_name, x + w / 2.0, icon_cy, icon_size, z=z + 3)
    txt(x + w / 2.0, title_y, title, size=title_size, weight="bold",
        color=NAVY, z=z + 4)
    if body:
        body_y = y + body_dy if body_dy is not None else (
            (title_y - 0.95 + y + 0.55) / 2.0
        )
        txt(x + w / 2.0, body_y, body, size=body_size, color=body_color,
            z=z + 4, linespacing=1.2)


def hcard(x, y, w, h, icon_name, title, body="", ec=BLUE, fc=WHITE,
          icon_size=7.0, title_size=8.8, body_size=6.2, z=5):
    card(x, y, w, h, fc=fc, ec=ec, lw=1.15, z=z)
    icon(icon_name, x + 0.85 + icon_size / 2.0, y + h / 2.0, icon_size,
         z=z + 3)
    tx = x + 0.85 + icon_size + 0.75
    if body:
        txt(tx, y + h * 0.68, title, size=title_size, weight="bold",
            color=NAVY, ha="left", z=z + 4)
        txt(tx, y + h * 0.33, body, size=body_size, color=INK, ha="left",
            z=z + 4, linespacing=1.25)
    else:
        txt(tx, y + h / 2.0, title, size=title_size, weight="bold",
            color=NAVY, ha="left", z=z + 4)


# -----------------------------------------------------------------------------
# Titre
# -----------------------------------------------------------------------------
txt(W / 2, 92.2,
    "SAA-C03 — Scalable Web Application with ALB and Auto Scaling",
    size=18, weight="bold", color=NAVY)
txt(W / 2, 89.4,
    "Architecture EC2 · Région us-east-1 · 2 Availability Zones · 100 % Terraform (hors achat du domaine) · AWS WAF · ALB · Auto Scaling · RDS PostgreSQL Multi-AZ",
    size=8.9, color=MUTED)

# -----------------------------------------------------------------------------
# Bandeau haut : flux dynamique + branche statique
# -----------------------------------------------------------------------------
TOP_Y, TOP_H = 70.7, 14.3
vcard(2.0, TOP_Y, 13.0, TOP_H, "client.png", "Client",
      "Navigateur web\nHTTPS 443", ec=INK, icon_size=5.7, title_size=9.0,
      body_size=6.1)
vcard(20.0, TOP_Y, 15.0, TOP_H, "route53.png", "Amazon Route 53",
      "Alias A → ALB\nHealth check HTTPS", ec="#5A45B8", icon_size=5.7,
      title_size=8.6, body_size=6.1)
vcard(40.0, TOP_Y, 15.0, TOP_H, "waf.png", "AWS WAF",
      "Règles managées\nOWASP · SQLi", ec=RED, icon_size=5.7,
      title_size=8.8, body_size=6.1)
vcard(73.0, TOP_Y, 15.0, TOP_H, "cloudfront.png", "Amazon CloudFront",
      "CDN HTTPS\ncache statique", ec="#5A45B8", icon_size=5.7,
      title_size=8.4, body_size=6.1)
vcard(93.0, TOP_Y, 15.5, TOP_H, "s3.png", "Amazon S3",
      "Bucket privé\nOAC · SSE-S3", ec=GREEN, icon_size=5.7,
      title_size=8.8, body_size=6.1)

# Flux 1, 2
arrow(15.0, 77.85, 19.8, 77.85)
step(17.5, 79.6, "1")
arrow(35.0, 77.85, 39.8, 77.85)
step(37.5, 79.6, "2")
# Flux 5 : branche statique (au-dessus des cartes)
ax.plot([8.5, 8.5, 80.5], [TOP_Y + TOP_H + 0.1, 87.2, 87.2],
        color="#5A45B8", lw=1.5, zorder=6, solid_capstyle="round")
arrow(80.5, 87.25, 80.5, TOP_Y + TOP_H + 0.2, color="#5A45B8", lw=1.5, z=7)
step(62.0, 87.2, "5", color="#5A45B8")
# CloudFront -> S3
arrow(88.0, 77.85, 92.8, 77.85, color=GREEN)
pill(90.4, 79.65, "OAC", color=GREEN, size=6.0)

# -----------------------------------------------------------------------------
# VPC + AZ
# -----------------------------------------------------------------------------
rrect(15.0, 12.8, 107.0, 56.2, fc=LIGHT_ROSE, ec="#E3A99B", lw=1.8,
      radius=1.8, z=1)
icon("vpc.png", 19.2, 66.8, 3.7, z=6)
txt(21.8, 67.25, "Amazon VPC · 10.0.0.0/16",
    size=10.3, weight="bold", color=NAVY, ha="left", z=9)
txt(21.8, 65.45, "Région us-east-1 · 2 Availability Zones",
    size=7.0, color=MUTED, ha="left", z=9)

# Internet Gateway (attache au VPC)
icon("igw.png", 101.0, 66.8, 3.3, z=6)
txt(103.4, 67.35, "Internet Gateway", size=7.0, weight="bold", color=NAVY,
    ha="left", z=9)
txt(103.4, 65.8, "0.0.0.0/0", size=6.0, color=MUTED, ha="left", z=9)

# Conteneurs AZ
rrect(16.7, 22.4, 50.7, 42.2, fc=WHITE, ec="#C4CDD5", lw=1.0, ls="--",
      radius=0.9, z=1.5, alpha=0.82)
rrect(69.6, 22.4, 50.7, 42.2, fc=WHITE, ec="#C4CDD5", lw=1.0, ls="--",
      radius=0.9, z=1.5, alpha=0.82)
txt(18.2, 63.2, "Availability Zone us-east-1a", size=8.1, weight="bold",
    color=NAVY, ha="left", z=9)
txt(71.1, 63.2, "Availability Zone us-east-1b", size=8.1, weight="bold",
    color=NAVY, ha="left", z=9)

# Sous-reseaux publics
for x0, title in ((18.1, "Public subnet 10.0.1.0/24 · NACL publique"),
                  (70.9, "Public subnet 10.0.2.0/24 · NACL publique")):
    rrect(x0, 43.0, 48.0, 18.6, fc=LIGHT_BLUE, ec=BLUE, lw=0.95,
          radius=0.75, z=2)
    txt(x0 + 1.1, 60.25, title, size=6.55, weight="bold", color=BLUE,
        ha="left", z=9)

# ALB (public, 2 AZ)
card(36.0, 47.3, 65.0, 11.9, fc=YELLOW, ec=YELLOW_EDGE, lw=1.45, z=4.5)
icon("alb.png", 42.8, 53.25, 7.4, z=8)
txt(48.0, 55.65, "Application Load Balancer (public)", size=9.4,
    weight="bold", color=NAVY, ha="left", z=10)
txt(48.0, 52.55,
    "HTTPS 443 (TLS 1.3) · HTTP 80 → 301 HTTPS · drop_invalid_header_fields",
    size=6.1, color=INK, ha="left", z=10)
txt(48.0, 50.55,
    "Target Group HTTP /health · 2 AZ · Security Group ALB",
    size=6.1, color=INK, ha="left", z=10)

# NAT Gateways (1 par AZ)
vcard(19.3, 46.8, 15.0, 11.0, "nat.png", "NAT Gateway 1",
      "EIP · sorties privées", ec=BLUE, icon_size=4.4, title_size=7.1,
      body_size=5.8, z=5)
vcard(102.7, 46.8, 15.0, 11.0, "nat.png", "NAT Gateway 2",
      "EIP · sorties privées", ec=BLUE, icon_size=4.4, title_size=7.1,
      body_size=5.8, z=5)

# Sous-reseaux prives
for x0, title in ((18.1, "Private subnet 10.0.11.0/24 · NACL privée"),
                  (70.9, "Private subnet 10.0.12.0/24 · NACL privée")):
    rrect(x0, 24.2, 48.0, 17.3, fc=LIGHT_GREEN, ec=GREEN, lw=0.95,
          radius=0.75, z=2)
    txt(x0 + 1.1, 40.15, title, size=6.55, weight="bold", color=GREEN,
        ha="left", z=9)

# EC2 applicatives (Auto Scaling Group sur 2 AZ)
vcard(19.3, 25.8, 16.0, 12.5, "ec2.png", "EC2 app #1",
      "ASG · nginx + Docker\nprivée · IMDSv2", ec=ORANGE, icon_size=5.0,
      title_size=7.6, body_size=5.7, z=5)
vcard(100.7, 25.8, 16.0, 12.5, "ec2.png", "EC2 app #2",
      "ASG · nginx + Docker\nprivée · IMDSv2", ec=ORANGE, icon_size=5.0,
      title_size=7.6, body_size=5.7, z=5)

# RDS PostgreSQL Multi-AZ
vcard(39.0, 25.8, 25.0, 12.5, "rds.png", "RDS PostgreSQL (Primary)",
      "Multi-AZ · chiffré · backups 1 j\nport 5432 · SG applicatif",
      ec="#3B48CC", icon_size=5.0, title_size=7.7, body_size=5.7, z=5)
vcard(72.0, 25.8, 25.0, 12.5, "rds.png", "RDS PostgreSQL (Standby)",
      "failover automatique\nmême endpoint · autre AZ",
      ec="#3B48CC", icon_size=5.0, title_size=7.7, body_size=5.7, z=5)

# Replication synchrone entre primary et standby
arrow(64.1, 31.3, 71.9, 31.3, color="#3B48CC", lw=1.25, ls="--",
      style="<|-|>", ms=8)
ax.text(68.0, 34.0, "réplication\nsynchrone", fontsize=5.2, color="#3B48CC",
        ha="center", va="center", zorder=11, linespacing=1.05,
        bbox=dict(boxstyle="round,pad=0.12", facecolor="#F7F7FF",
                  edgecolor="none"))

# EFS partage entre les 2 AZ
card(35.0, 15.2, 68.0, 5.9, fc=LIGHT_PURPLE, ec=PURPLE, lw=1.1, z=4)
icon("efs.png", 38.7, 18.15, 4.3, z=8)
txt(42.0, 19.30, "Amazon EFS partagé · /mnt/efs", size=7.3, weight="bold",
    color=NAVY, ha="left", z=9)
txt(42.0, 17.05, "Mount targets dans les 2 AZ · NFS 2049 · chiffré au repos",
    size=6.0, color=INK, ha="left", z=9)

# -----------------------------------------------------------------------------
# Flux applicatifs numerotes
# -----------------------------------------------------------------------------
# 3 : WAF -> ALB
arrow(52.5, TOP_Y - 0.15, 57.8, 59.35, color=RED, lw=1.9, rad=-0.12)
step(54.6, 65.2, "3", color=RED)

# 4a / 4b : ALB -> EC2 (HTTP 80)
arrow(46.0, 47.15, 29.0, 38.45, color=ORANGE, lw=1.8, rad=0.10)
step(38.6, 43.6, "4a", color=ORANGE)
pill(34.6, 45.2, "HTTP :80", color=ORANGE, size=5.9)
arrow(91.0, 47.15, 107.5, 38.45, color=ORANGE, lw=1.8, rad=-0.10)
step(98.7, 43.6, "4b", color=ORANGE)
pill(104.6, 45.2, "HTTP :80", color=ORANGE, size=5.9)

# 6a / 6b : EC2 -> RDS (5432)
arrow(35.45, 30.2, 38.85, 30.2, color=RED, lw=1.4, ms=9)
step(37.15, 32.3, "6a", color=RED, r=0.72, size=6.3)
arrow(100.55, 30.2, 97.15, 30.2, color=RED, lw=1.4, ms=9)
step(98.85, 32.3, "6b", color=RED, r=0.72, size=6.3)
pill(37.15, 28.55, "5432", color=RED, size=5.5)
pill(98.85, 28.55, "5432", color=RED, size=5.5)

# EC2 <-> EFS (NFS 2049)
arrow(28.2, 25.75, 39.0, 21.15, color=PURPLE, lw=1.15, ls="--", ms=8)
arrow(107.8, 25.75, 99.0, 21.15, color=PURPLE, lw=1.15, ls="--", ms=8)
pill(32.8, 23.65, "NFS", color=PURPLE, size=5.4)
pill(103.8, 23.65, "NFS", color=PURPLE, size=5.4)

# -----------------------------------------------------------------------------
# Colonne droite : exploitation, observabilite, identite
# -----------------------------------------------------------------------------
txt(126.5, 66.8, "Exploitation & services managés", size=9.2, weight="bold",
    color=NAVY, ha="left", z=9)

hcard(126.5, 50.5, 39.5, 13.5, "systems-manager.png",
      "AWS Systems Manager",
      "Session Manager · sans bastion\nport 22 fermé · CloudTrail",
      ec=PURPLE, fc=LIGHT_PURPLE, icon_size=7.2, title_size=8.6,
      body_size=6.0, z=5)
# 7 : session SSM vers EC2
arrow(126.35, 54.0, 116.75, 36.4, color=PURPLE, lw=1.35, ls="--",
      rad=0.10, ms=9)
step(122.0, 45.6, "7", color=PURPLE, r=0.8, size=7.2)
pill(122.3, 48.4, "session SSM", color=PURPLE, size=5.4)

hcard(126.5, 32.0, 39.5, 13.5, "cloudwatch.png",
      "CloudWatch + SNS",
      "Dashboard · alarmes · logs WAF\nmétriques ALB/ASG/RDS → e-mail",
      ec="#C9256A", fc="#FDF1F6", icon_size=7.2, title_size=8.6,
      body_size=5.85, z=5)
# 8 : metriques / logs vers CloudWatch
arrow(122.1, 43.6, 126.35, 40.0, color="#C9256A", lw=1.3, ls="--", ms=8,
      rad=-0.15)
step(123.4, 42.8, "8", color="#C9256A", r=0.78, size=7.2)

# Identite, images et secrets
card(126.5, 13.8, 39.5, 15.4, fc=WHITE, ec=BORDER, lw=1.1, z=5)
txt(146.25, 27.4, "Identité, images & secrets", size=8.4, weight="bold",
    color=NAVY, z=9)
for cx, ic, lab in ((134.0, "iam.png", "IAM (rôle)"),
                    (146.25, "ecr.png", "Amazon ECR"),
                    (158.5, "parameter-store.png", "SSM SecureString")):
    icon(ic, cx, 22.4, 4.7, z=8)
    txt(cx, 19.05, lab, size=6.0, weight="bold", color=INK, z=9)
txt(146.25, 16.15, "images sha-<commit> · state S3 distant",
    size=5.75, color=MUTED, z=9)
# ECR / secrets vers les instances
arrow(126.35, 18.4, 116.75, 27.4, color=MUTED, lw=1.15, ls="--", ms=8,
      rad=-0.12)
pill(121.2, 22.1, "pull ECR / secrets", color=MUTED, size=5.2,
     weight="normal")

# -----------------------------------------------------------------------------
# Legende / pied de page
# -----------------------------------------------------------------------------
ax.plot([2.0, 166.0], [10.6, 10.6], color=BORDER, lw=0.9, zorder=3)
txt(2.2, 8.65,
    "Flux : 1 DNS Route 53 (Alias A + health check) → 2 AWS WAF → 3 ALB HTTPS 443 (HTTP 80 → 301) → 4a/4b Target Group /health → EC2 privées (ASG min 2 / max 4, 2 AZ) → 6a/6b RDS PostgreSQL Multi-AZ (5432) · EFS (2049)",
    size=6.75, weight="bold", color=NAVY, ha="left", z=9)
txt(2.2, 6.55,
    "Statique : 5 CloudFront → S3 privé (OAC)  ·  Ops : 7 SSM Session Manager (sans port 22)  ·  Observabilité : 8 CloudWatch + SNS  ·  Identité : rôle IAM instance, images ECR sha-<commit>, secrets SSM, state Terraform S3",
    size=6.6, color=INK, ha="left", z=9)
txt(2.2, 4.45,
    "Région us-east-1 · VPC 10.0.0.0/16 · 2 AZ · 1 NAT Gateway par AZ · NACLs et Security Groups explicites · chiffrement au repos · aucune ressource créée à la main hors achat du domaine · pas de Redis",
    size=6.6, color=INK, ha="left", z=9)
txt(2.2, 2.15,
    "Icônes AWS Architecture Icons · source éditable : docs/architecture.drawio · généré par docs/generate_architecture.py",
    size=6.2, color=MUTED, ha="left", z=9)

out = Path(__file__).resolve().parent / "architecture.png"
fig.savefig(out, dpi=160, facecolor=WHITE)
plt.close(fig)
print(f"Diagramme genere : {out}")
