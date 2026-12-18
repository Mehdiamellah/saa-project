"""
Genere docs/architecture.png : schema d'architecture du projet SAA-C03.

Usage :
    python docs/generate_architecture.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# Palette AWS-inspired
NAVY = "#232F3E"
ORANGE = "#FF9900"
BLUE = "#146EB4"
LIGHT_BLUE = "#E6F2FB"
GREEN = "#3F8624"
LIGHT_GREEN = "#E8F5E4"
PURPLE = "#6B3FA0"
LIGHT_PURPLE = "#F1EAF9"
RED = "#D13212"
LIGHT_RED = "#FDEDEA"
GRAY = "#F2F3F3"
MID_GRAY = "#879596"
WHITE = "#FFFFFF"
YELLOW = "#FFF4D6"

fig, ax = plt.subplots(figsize=(18, 11.25), dpi=150)
ax.set_xlim(0, 120)
ax.set_ylim(0, 75)
ax.axis("off")
fig.patch.set_facecolor(WHITE)


def box(x, y, w, h, title, body="", fc=WHITE, ec=NAVY, lw=1.4,
        title_size=10, body_size=8, title_color=NAVY, rounded=True, z=2,
        align="center"):
    """Dessine une boite avec un titre et un corps de texte."""
    style = "round,pad=0.02,rounding_size=0.8" if rounded else "square,pad=0"
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle=style,
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z,
    )
    ax.add_patch(patch)
    cx = x + w / 2 if align == "center" else x + 0.8
    ha = "center" if align == "center" else "left"
    if body:
        ax.text(cx, y + h * 0.66, title, ha=ha, va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=z + 1)
        ax.text(cx, y + h * 0.30, body, ha=ha, va="center",
                fontsize=body_size, color=NAVY, linespacing=1.25, zorder=z + 1)
    else:
        ax.text(cx, y + h / 2, title, ha=ha, va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=z + 1)
    return patch


def container(x, y, w, h, title, fc=WHITE, ec=NAVY, lw=1.6, title_color=NAVY,
              title_size=10, ls="--", alpha=1.0, z=1):
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=1.0",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls,
        alpha=alpha, zorder=z,
    )
    ax.add_patch(patch)
    if title:
        ax.text(x + 1.0, y + h - 1.3, title, ha="left", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=z + 1)
    return patch


def arrow(x1, y1, x2, y2, color=NAVY, lw=1.8, style="->", ls="-",
          connectionstyle="arc3,rad=0", z=5):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle=style, mutation_scale=14,
        linewidth=lw, color=color, linestyle=ls,
        connectionstyle=connectionstyle, zorder=z,
        shrinkA=2, shrinkB=2,
    ))


def label(x, y, text, size=7.5, color=NAVY, weight="normal", ha="center", z=7, bg=None):
    bbox = dict(boxstyle="round,pad=0.18", facecolor=bg, edgecolor="none") if bg else None
    ax.text(x, y, text, ha=ha, va="center", fontsize=size, color=color,
            fontweight=weight, zorder=z, bbox=bbox)


# -----------------------------------------------------------------------------
# Titre
# -----------------------------------------------------------------------------
ax.text(60, 73.4,
        "SAA-C03 — Scalable Web Application with ALB and Auto Scaling (EC2, us-east-1)",
        ha="center", va="center", fontsize=17, fontweight="bold", color=NAVY)
ax.text(60, 70.9,
        "Terraform · VPC Multi-AZ · WAF · ALB public · ASG privé · RDS PostgreSQL Multi-AZ · CloudFront + S3 (OAC) · SSM · CloudWatch + SNS",
        ha="center", va="center", fontsize=9.5, color=MID_GRAY)

# -----------------------------------------------------------------------------
# Bandeau haut : Internet -> Route 53 -> WAF -> ALB, ACM
# -----------------------------------------------------------------------------
box(2, 61.5, 14, 6.5, "Internet", "Utilisateur / navigateur", fc=GRAY, ec=NAVY, title_size=10)
box(21, 61.5, 20, 6.5, "Route 53", "Alias A → ALB\nevaluate_target_health = true\nHealth check HTTPS", fc=LIGHT_PURPLE, ec=PURPLE, title_size=10, body_size=7.5)
box(46, 61.5, 20, 6.5, "AWS WAF (régional)", "Managed Rules :\nCommonRuleSet · KnownBadInputs · SQLi", fc=LIGHT_RED, ec=RED, title_size=10, body_size=7.5)
box(74, 61.5, 18, 6.5, "ACM (us-east-1)", "Certificat TLS validé par DNS\n(validation Route 53)", fc=LIGHT_BLUE, ec=BLUE, title_size=10, body_size=7.5)

arrow(16, 64.75, 20.8, 64.75)
arrow(41.2, 64.75, 45.8, 64.75)
arrow(56, 61.3, 56, 49.7, color=RED, lw=2.2)  # WAF -> ALB
label(57.4, 58.2, "WAF -> ALB", size=6.8, color=RED, ha="left")
arrow(80, 61.3, 68.5, 49.7, color=BLUE, lw=1.5, ls="--", connectionstyle="arc3,rad=-0.12")
label(79.5, 57.2, "Certificat TLS", size=6.8, color=BLUE, ha="left")

# Static assets (CloudFront + S3) en haut a droite
box(96, 63.0, 22, 5.5, "CloudFront (CDN)", "Cache assets statiques · HTTPS", fc=LIGHT_BLUE, ec=BLUE, title_size=9.5, body_size=7.3)
box(96, 56.0, 22, 5.5, "Amazon S3 (privé)", "Bucket assets · OAC · SSE-S3 · versioning", fc=LIGHT_GREEN, ec=GREEN, title_size=9.5, body_size=7.3)
arrow(104, 62.8, 104, 61.7)

# -----------------------------------------------------------------------------
# VPC
# -----------------------------------------------------------------------------
container(2.5, 7.0, 91.5, 52.5, "VPC 10.0.0.0/16 — Multi-AZ (2 AZ)", fc="#FBFCFD", ec=ORANGE, lw=2.2, title_color=NAVY, title_size=11)

# AZ containers
container(4.5, 9.0, 42.5, 48.0, "AZ us-east-1a", fc=WHITE, ec=MID_GRAY, lw=1.2, title_size=9.5)
container(48.5, 9.0, 42.5, 48.0, "AZ us-east-1b", fc=WHITE, ec=MID_GRAY, lw=1.2, title_size=9.5)

# Sous-reseaux publics
container(6.0, 33.5, 39.5, 21.0, "", fc=LIGHT_BLUE, ec=BLUE, lw=1.1, ls="-")
ax.text(7.0, 52.7, "Public subnet 10.0.1.0/24 · NACL publique explicite",
        fontsize=7.4, fontweight="bold", color=BLUE, ha="left", va="center")

container(50.0, 33.5, 39.5, 21.0, "", fc=LIGHT_BLUE, ec=BLUE, lw=1.1, ls="-")
ax.text(51.0, 52.7, "Public subnet 10.0.2.0/24 · NACL publique explicite",
        fontsize=7.4, fontweight="bold", color=BLUE, ha="left", va="center")

# ALB (spanning 2 AZ public subnets)
box(27.0, 38.0, 42.0, 11.5, "Application Load Balancer public",
    "HTTPS 443 (TLS 1.3) · HTTP 80 → 301 HTTPS\nListener rules · Target Group HTTP /health\ndrop_invalid_header_fields · 2 AZ",
    fc=YELLOW, ec=ORANGE, lw=1.8, title_size=9.5, body_size=7.3, z=4)

# NAT gateways
box(7.2, 38.0, 17.0, 7.0, "NAT Gateway 1", "EIP · sorties privées", fc=WHITE, ec=BLUE, title_size=8.2, body_size=6.8)
box(71.8, 38.0, 17.0, 7.0, "NAT Gateway 2", "EIP · sorties privées", fc=WHITE, ec=BLUE, title_size=8.2, body_size=6.8)

label(15.7, 36.3, "RT public: 0.0.0.0/0 → IGW", size=6.4, color=MID_GRAY)
label(80.3, 36.3, "RT public: 0.0.0.0/0 → IGW", size=6.4, color=MID_GRAY)

# Sous-reseaux prives
container(6.0, 10.8, 39.5, 20.5, "", fc=LIGHT_GREEN, ec=GREEN, lw=1.1, ls="-")
ax.text(7.0, 30.0, "Private subnet 10.0.11.0/24 · NACL privée explicite",
        fontsize=7.4, fontweight="bold", color=GREEN, ha="left", va="center")

container(50.0, 10.8, 39.5, 20.5, "", fc=LIGHT_GREEN, ec=GREEN, lw=1.1, ls="-")
ax.text(51.0, 30.0, "Private subnet 10.0.12.0/24 · NACL privée explicite",
        fontsize=7.4, fontweight="bold", color=GREEN, ha="left", va="center")

# EC2 applicatives
box(7.5, 17.5, 15.5, 10.3, "EC2 app #1",
    "nginx + Docker\nASG (min 2 / max 4)\nInstance privée · IMDSv2",
    fc=WHITE, ec=GREEN, lw=1.5, title_size=8.6, body_size=6.8)
box(70.0, 17.5, 15.5, 10.3, "EC2 app #2",
    "nginx + Docker\nASG (min 2 / max 4)\nInstance privée · IMDSv2",
    fc=WHITE, ec=GREEN, lw=1.5, title_size=8.6, body_size=6.8)

# RDS Multi-AZ
box(26.0, 17.5, 14.5, 10.3, "RDS PostgreSQL",
    "PRIMARY\nMulti-AZ\n5432 (SG app)",
    fc=LIGHT_RED, ec=RED, lw=1.5, title_size=8.2, body_size=6.8)
box(54.0, 17.5, 14.5, 10.3, "RDS PostgreSQL",
    "STANDBY\nMulti-AZ\nfailover auto",
    fc=LIGHT_RED, ec=RED, lw=1.5, title_size=8.2, body_size=6.8)
arrow(40.7, 22.65, 53.8, 22.65, color=RED, lw=1.3, ls="--", style="<->")
label(47.25, 24.1, "réplication\nsynchrone", size=5.9, color=RED)
label(47.25, 16.1, "RDS Multi-AZ · sous-réseaux privés · chiffrement · backups 1 j (limite Free)",
      size=6.4, color=RED, weight="bold")

# EFS shared
box(25.5, 11.0, 44.5, 3.5, "Amazon EFS partagé (/mnt/efs) — mount targets dans les 2 AZ · NFS 2049",
    "", fc=LIGHT_PURPLE, ec=PURPLE, lw=1.2, title_size=7.0)

# Route tables privees
label(15.7, 14.2, "RT privé: 0.0.0.0/0 → NAT de l'AZ\n+ endpoint gateway S3", size=6.1, color=MID_GRAY)
label(80.3, 14.2, "RT privé: 0.0.0.0/0 → NAT de l'AZ\n+ endpoint gateway S3", size=6.1, color=MID_GRAY)

# Fleches applicatives
arrow(39.0, 38.0, 19.0, 28.0, color=ORANGE, lw=1.9)
arrow(57.0, 38.0, 77.5, 28.0, color=ORANGE, lw=1.9)
label(26.5, 33.6, "HTTP :80", size=6.8, color=ORANGE, weight="bold")
label(69.0, 33.6, "HTTP :80", size=6.8, color=ORANGE, weight="bold")

arrow(15.5, 17.4, 32.0, 17.4, color=RED, lw=1.4, connectionstyle="arc3,rad=-0.25")
label(14.0, 16.0, "5432", size=6.3, color=RED)
arrow(77.5, 17.4, 68.7, 17.4, color=RED, lw=1.4, connectionstyle="arc3,rad=0.25")
label(79.0, 16.0, "5432", size=6.3, color=RED)

arrow(20.0, 17.4, 27.0, 14.3, color=PURPLE, lw=1.2, ls="--")
arrow(73.0, 17.4, 68.5, 14.3, color=PURPLE, lw=1.2, ls="--")
label(22.8, 14.8, "NFS", size=5.9, color=PURPLE)

# NAT paths (light dashed)
arrow(15.5, 27.8, 15.7, 37.8, color=BLUE, lw=1.0, ls=":", connectionstyle="arc3,rad=0.1")
arrow(80.2, 27.8, 80.3, 37.8, color=BLUE, lw=1.0, ls=":", connectionstyle="arc3,rad=-0.1")

# -----------------------------------------------------------------------------
# Colonne droite : services manages
# -----------------------------------------------------------------------------
box(96, 46.0, 22, 8.0, "AWS Systems Manager",
    "Session Manager (sans bastion, sans port 22)\nIAM role → SSM Agent · CloudTrail",
    fc=LIGHT_PURPLE, ec=PURPLE, title_size=9.2, body_size=7.0)
arrow(96, 50.0, 85.5, 24.0, color=PURPLE, lw=1.3, ls="--", connectionstyle="arc3,rad=0.05")
label(92.5, 42.0, "session SSM", size=6.5, color=PURPLE, ha="right")

box(96, 32.5, 22, 9.0, "CloudWatch + SNS",
    "Dashboard · alarmes ALB / ASG / RDS\nRoute 53 health check → e-mail SNS\nLogs WAF (14 j)",
    fc=LIGHT_BLUE, ec=BLUE, title_size=9.2, body_size=7.0)
arrow(92.0, 37.0, 95.8, 37.0, color=BLUE, lw=1.1, ls="--")

box(96, 18.5, 22, 10.5, "IAM · ECR · Terraform",
    "Rôle d'instance (SSM, ECR, S3, EFS, SSM)\nECR images taguées sha-<commit>\nState distant S3 + verrouillage natif\nSecrets SSM SecureString",
    fc=GRAY, ec=NAVY, title_size=9.2, body_size=6.9)

box(96, 7.0, 22, 8.0, "NACLs & Security Groups",
    "NACL publique (80/443, éphémères)\nNACL privée (VPC → app/RDS/EFS)\nSG par couche · zéro port 22",
    fc=WHITE, ec=NAVY, title_size=9.0, body_size=6.8)

# -----------------------------------------------------------------------------
# Legende / flux
# -----------------------------------------------------------------------------
ax.text(2.5, 3.2,
        "Flux : Internet → Route 53 (Alias A) → AWS WAF → ALB HTTPS 443 → EC2 privées (ASG target tracking) → RDS PostgreSQL Multi-AZ / EFS     |     "
        "Statique : CloudFront → S3 (OAC)     |     Ops : SSM Session Manager     |     Observabilité : CloudWatch → SNS",
        ha="left", va="center", fontsize=7.8, color=NAVY, fontweight="bold")
ax.text(2.5, 1.0,
        "Région : us-east-1 · 2 AZ · 1 NAT Gateway par AZ · Terraform uniquement · pas de Redis · diagramme généré par docs/generate_architecture.py",
        ha="left", va="center", fontsize=7.2, color=MID_GRAY)

out = Path(__file__).resolve().parent / "architecture.png"
plt.savefig(out, bbox_inches="tight", facecolor=WHITE, dpi=150)
print(f"Diagramme genere : {out}")
