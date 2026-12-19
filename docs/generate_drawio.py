"""
Genere docs/architecture.drawio : version editable draw.io du schema d'architecture
AWS du projet SAA-C03 (memes icones officielles que docs/architecture.png).

Usage :
    python docs/generate_drawio.py
"""
from __future__ import annotations

import base64
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
ICON_DIR = BASE / "icons" / "aws"
OUT = BASE / "architecture.drawio"

# -----------------------------------------------------------------------------
# Palette AWS / coordonnees (systeme 168 x 94.5, identique au PNG)
# -----------------------------------------------------------------------------
W, H = 168.0, 94.5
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
ROSE = "#B8375A"
LIGHT_ROSE = "#FDF1EE"
YELLOW = "#FFF7E6"
YELLOW_EDGE = "#D98B00"
WHITE = "#FFFFFF"
BORDER = "#D5DCE3"

FONT_SCALE = 1.39  # 1 pt (figure 16.8 in) -> pixels draw.io (1 unite = 10 px)

# -----------------------------------------------------------------------------
# Construction XML
# -----------------------------------------------------------------------------
mxfile = ET.Element("mxfile", {
    "host": "app.diagrams.net", "modified": "2026-12-19T12:00:00.000Z",
    "agent": "Mozilla/5.0", "etag": "saa-architecture-aws", "version": "24.0.0",
    "type": "device",
})
diagram = ET.SubElement(mxfile, "diagram", {
    "id": "saa-c03-architecture", "name": "Architecture SAA-C03",
})
model = ET.SubElement(diagram, "mxGraphModel", {
    "dx": "1700", "dy": "1000", "grid": "1", "gridSize": "10", "guides": "1",
    "tooltips": "1", "connect": "1", "arrows": "1", "fold": "1", "page": "1",
    "pageScale": "1", "pageWidth": "1680", "pageHeight": "945", "math": "0",
    "shadow": "0", "background": WHITE,
})
root = ET.SubElement(model, "root")
ET.SubElement(root, "mxCell", {"id": "0"})
ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

_layers: dict[str, list] = {
    "containers": [], "cards": [], "edges": [], "icons": [], "texts": [],
    "overlays": [],
}
_id = 0


def uid(prefix: str) -> str:
    global _id
    _id += 1
    return f"{prefix}-{_id}"


def px(v: float) -> float:
    return round(v * 10.0, 1)


def py(y_bottom: float) -> float:
    """Coordonnee y (depuis le bas, unites) -> pixels draw.io (depuis le haut)."""
    return round((H - y_bottom) * 10.0, 1)


def esc(s: str) -> str:
    return s.replace("\n", "<br>")


def add_vertex(layer: str, value: str, style: str,
               x_left: float, y_top_px: float, w_px: float, h_px: float,
               cid: str | None = None) -> str:
    cid = cid or uid(layer)
    cell = {
        "id": cid, "value": value, "style": style, "vertex": "1",
        "parent": "1",
    }
    _layers[layer].append((cell, x_left, y_top_px, w_px, h_px))
    return cid


def add_rect(layer: str, x: float, y: float, w: float, h: float, *,
             fill: str, stroke: str, sw: float = 1.2, radius: float = 6,
             dashed: bool = False, opacity: float | None = None,
             cid: str | None = None) -> str:
    style = (
        f"rounded=1;arcSize={radius};whiteSpace=wrap;html=1;"
        f"fillColor={fill};strokeColor={stroke};strokeWidth={sw};"
    )
    if dashed:
        style += "dashed=1;dashPattern=6 4;"
    if opacity is not None:
        style += f"fillOpacity={round(opacity * 100)};"
    return add_vertex(layer, "", style, px(x), py(y + h), px(w), px(h), cid)


_icon_b64: dict[str, str] = {}


def icon_b64(name: str) -> str:
    if name not in _icon_b64:
        raw = (ICON_DIR / name).read_bytes()
        _icon_b64[name] = base64.b64encode(raw).decode("ascii")
    return _icon_b64[name]


def add_icon(name: str, cx: float, cy: float, size: float) -> str:
    style = (
        "shape=image;verticalLabelPosition=bottom;verticalAlign=top;"
        "imageAspect=0;aspect=fixed;"
        f"image=data:image/png,{icon_b64(name)};"
    )
    half = size / 2.0
    return add_vertex("icons", "", style, px(cx - half), py(cy + half),
                      px(size), px(size))


def est_width(s: str, size_pt: float) -> float:
    longest = max((len(line) for line in s.split("\n")), default=1)
    return round((longest * size_pt * FONT_SCALE * 0.60 + 26) / 10.0, 1)


def add_text(cx: float, cy: float, s: str, size_pt: float, color: str = INK,
             *, bold: bool = False, ha: str = "center",
             w: float | None = None, z: str = "texts") -> str:
    font_px = round(size_pt * FONT_SCALE, 1)
    n_lines = s.count("\n") + 1
    h_px = round(font_px * (1.25 * n_lines + 0.35), 1)
    if w is None:
        w = est_width(s, size_pt)
    w_px = px(w)
    if ha == "left":
        left_px = px(cx)
    else:
        left_px = px(cx) - w_px / 2.0
    style = (
        "text;html=1;strokeColor=none;fillColor=none;"
        f"align={ha};verticalAlign=middle;whiteSpace=wrap;rounded=0;"
        f"fontFamily=Helvetica;fontSize={font_px};fontColor={color};"
    )
    if bold:
        style += "fontStyle=1;"
    return add_vertex(z, esc(s), style, left_px,
                      round(py(cy) - h_px / 2.0, 1), w_px, h_px)


def add_edge(pts: list[tuple[float, float]], color: str, *, lw: float = 1.5,
             dashed: bool = False, double: bool = False, curved: bool = False,
             end_arrow: bool = True) -> str:
    style = (
        f"edgeStyle=none;rounded=0;html=1;strokeColor={color};"
        f"strokeWidth={round(lw * 1.4, 1)};"
    )
    if end_arrow:
        style += "endArrow=block;endFill=1;endSize=6;"
    else:
        style += "endArrow=none;"
    if double:
        style += "startArrow=block;startFill=1;startSize=6;"
    if dashed:
        style += "dashed=1;dashPattern=6 4;"
    if curved:
        style += "curved=1;"
    cid = uid("edge")
    cell = {"id": cid, "value": "", "style": style, "edge": "1", "parent": "1"}
    geom = ET.Element("mxGeometry", {"relative": "1", "as": "geometry"})
    sx, sy = pts[0]
    tx, ty = pts[-1]
    ET.SubElement(geom, "mxPoint", {"x": str(px(sx)), "y": str(py(sy)),
                                    "as": "sourcePoint"})
    ET.SubElement(geom, "mxPoint", {"x": str(px(tx)), "y": str(py(ty)),
                                    "as": "targetPoint"})
    if len(pts) > 2:
        arr = ET.SubElement(geom, "Array", {"as": "points"})
        for wx, wy in pts[1:-1]:
            ET.SubElement(arr, "mxPoint", {"x": str(px(wx)), "y": str(py(wy))})
    _layers["edges"].append((cell, geom))
    return cid


def add_step(cx: float, cy: float, label: str, color: str = NAVY,
             r: float = 0.88, size_pt: float = 7.8) -> str:
    font_px = round(size_pt * FONT_SCALE, 1)
    style = (
        "ellipse;whiteSpace=wrap;html=1;aspect=fixed;"
        f"fillColor={WHITE};strokeColor={color};strokeWidth=1.7;"
        f"fontColor={color};fontStyle=1;fontFamily=Helvetica;fontSize={font_px};"
    )
    d = r * 2.0
    return add_vertex("overlays", label, style, px(cx - r), py(cy + r),
                      px(d), px(d))


def add_pill(cx: float, cy: float, label: str, color: str, *,
             size_pt: float = 6.0, bg: str = WHITE, bold: bool = True) -> str:
    font_px = round(size_pt * FONT_SCALE, 1)
    w = (len(label) * font_px * 0.60 + 12) / 10.0
    h = (font_px * 1.55 + 4) / 10.0
    style = (
        "rounded=1;arcSize=30;whiteSpace=wrap;html=1;"
        f"fillColor={bg};strokeColor=none;align=center;verticalAlign=middle;"
        f"fontFamily=Helvetica;fontSize={font_px};fontColor={color};"
    )
    if bold:
        style += "fontStyle=1;"
    return add_vertex("overlays", label, style, px(cx - w / 2), py(cy + h / 2),
                      px(w), px(h))


def add_vcard(x: float, y: float, w: float, h: float, icon_name: str,
              title: str, body: str, *, ec: str, fc: str = WHITE,
              icon_size: float, title_size: float, body_size: float) -> None:
    add_rect("cards", x, y, w, h, fill=fc, stroke=ec, sw=1.6, radius=8)
    cx = x + w / 2.0
    icon_cy = y + h - 0.75 - icon_size / 2.0
    title_y = y + h - 0.75 - icon_size - 1.15
    body_y = (title_y - 0.95 + y + 0.55) / 2.0
    add_icon(icon_name, cx, icon_cy, icon_size)
    add_text(cx, title_y, title, title_size, NAVY, bold=True, w=w - 0.8)
    add_text(cx, body_y, body, body_size, INK, w=w - 0.8)


def add_hcard(x: float, y: float, w: float, h: float, icon_name: str,
              title: str, body: str, *, ec: str, fc: str = WHITE,
              icon_size: float, title_size: float, body_size: float) -> None:
    add_rect("cards", x, y, w, h, fill=fc, stroke=ec, sw=1.6, radius=8)
    icon_cx = x + 0.85 + icon_size / 2.0
    add_icon(icon_name, icon_cx, y + h / 2.0, icon_size)
    tx = x + 0.85 + icon_size + 0.75
    add_text(tx, y + h * 0.68, title, title_size, NAVY, bold=True, ha="left",
             w=w - (tx - x) - 0.6)
    add_text(tx, y + h * 0.33, body, body_size, INK, ha="left",
             w=w - (tx - x) - 0.6)


# -----------------------------------------------------------------------------
# Conteneurs : VPC, AZ, sous-reseaux
# -----------------------------------------------------------------------------
add_rect("containers", 15.0, 12.8, 107.0, 56.2, fill=LIGHT_ROSE,
         stroke="#E3A99B", sw=2.0, radius=3)
add_text(21.8, 67.25, "Amazon VPC · 10.0.0.0/16", 10.3, NAVY, bold=True,
         ha="left", w=46)
add_text(21.8, 65.45, "Région us-east-1 · 2 Availability Zones", 7.0, MUTED,
         ha="left", w=40)
add_icon("vpc.png", 19.2, 66.8, 3.7)

add_icon("igw.png", 101.0, 66.8, 3.3)
add_text(103.4, 67.35, "Internet Gateway", 7.0, NAVY, bold=True, ha="left",
         w=18)
add_text(103.4, 65.8, "0.0.0.0/0", 6.0, MUTED, ha="left", w=10)

for x0, label in ((16.7, "Availability Zone us-east-1a"),
                  (69.6, "Availability Zone us-east-1b")):
    add_rect("containers", x0, 22.4, 50.7, 42.2, fill=WHITE,
             stroke="#C4CDD5", sw=1.2, radius=4, dashed=True, opacity=0.82)
    add_text(x0 + 1.5, 63.2, label, 8.1, NAVY, bold=True, ha="left", w=32)

for x0, label in ((18.1, "Public subnet 10.0.1.0/24 · NACL publique"),
                  (70.9, "Public subnet 10.0.2.0/24 · NACL publique")):
    add_rect("containers", x0, 43.0, 48.0, 18.6, fill=LIGHT_BLUE,
             stroke=BLUE, sw=1.2, radius=4)
    add_text(x0 + 1.1, 60.25, label, 6.55, BLUE, bold=True, ha="left", w=38)

for x0, label in ((18.1, "Private subnet 10.0.11.0/24 · NACL privée"),
                  (70.9, "Private subnet 10.0.12.0/24 · NACL privée")):
    add_rect("containers", x0, 24.2, 48.0, 17.3, fill=LIGHT_GREEN,
             stroke=GREEN, sw=1.2, radius=4)
    add_text(x0 + 1.1, 40.15, label, 6.55, GREEN, bold=True, ha="left", w=38)

# -----------------------------------------------------------------------------
# Cartes de services
# -----------------------------------------------------------------------------
TOP_Y, TOP_H = 70.7, 14.3
add_vcard(2.0, TOP_Y, 13.0, TOP_H, "client.png", "Client",
          "Navigateur web\nHTTPS 443", ec=INK, icon_size=5.7,
          title_size=9.0, body_size=6.1)
add_vcard(20.0, TOP_Y, 15.0, TOP_H, "route53.png", "Amazon Route 53",
          "Alias A → ALB\nHealth check HTTPS", ec="#5A45B8", icon_size=5.7,
          title_size=8.6, body_size=6.1)
add_vcard(40.0, TOP_Y, 15.0, TOP_H, "waf.png", "AWS WAF",
          "Règles managées\nOWASP · SQLi", ec=RED, icon_size=5.7,
          title_size=8.8, body_size=6.1)
add_vcard(73.0, TOP_Y, 15.0, TOP_H, "cloudfront.png", "Amazon CloudFront",
          "CDN HTTPS\ncache statique", ec="#5A45B8", icon_size=5.7,
          title_size=8.4, body_size=6.1)
add_vcard(93.0, TOP_Y, 15.5, TOP_H, "s3.png", "Amazon S3",
          "Bucket privé\nOAC · SSE-S3", ec=GREEN, icon_size=5.7,
          title_size=8.8, body_size=6.1)

# ALB public
add_rect("cards", 36.0, 47.3, 65.0, 11.9, fill=YELLOW, stroke=YELLOW_EDGE,
         sw=2.0, radius=8)
add_icon("alb.png", 42.8, 53.25, 7.4)
add_text(48.0, 55.65, "Application Load Balancer (public)", 9.4, NAVY,
         bold=True, ha="left", w=52)
add_text(48.0, 52.55,
         "HTTPS 443 (TLS 1.3) · HTTP 80 → 301 HTTPS · drop_invalid_header_fields",
         6.1, INK, ha="left", w=52.5)
add_text(48.0, 50.55,
         "Target Group HTTP /health · 2 AZ · Security Group ALB",
         6.1, INK, ha="left", w=52.5)

# NAT Gateways
add_vcard(19.3, 46.8, 15.0, 11.0, "nat.png", "NAT Gateway 1",
          "EIP · sorties privées", ec=BLUE, icon_size=4.4,
          title_size=7.1, body_size=5.8)
add_vcard(102.7, 46.8, 15.0, 11.0, "nat.png", "NAT Gateway 2",
          "EIP · sorties privées", ec=BLUE, icon_size=4.4,
          title_size=7.1, body_size=5.8)

# EC2 applicatives (ASG)
add_vcard(19.3, 25.8, 16.0, 12.5, "ec2.png", "EC2 app #1",
          "ASG · nginx + Docker\nprivée · IMDSv2", ec=ORANGE, icon_size=5.0,
          title_size=7.6, body_size=5.7)
add_vcard(100.7, 25.8, 16.0, 12.5, "ec2.png", "EC2 app #2",
          "ASG · nginx + Docker\nprivée · IMDSv2", ec=ORANGE, icon_size=5.0,
          title_size=7.6, body_size=5.7)

# RDS PostgreSQL Multi-AZ
add_vcard(39.0, 25.8, 25.0, 12.5, "rds.png", "RDS PostgreSQL (Primary)",
          "Multi-AZ · chiffré · backups 1 j\nport 5432 · SG applicatif",
          ec="#3B48CC", icon_size=5.0, title_size=7.7, body_size=5.7)
add_vcard(72.0, 25.8, 25.0, 12.5, "rds.png", "RDS PostgreSQL (Standby)",
          "failover automatique\nmême endpoint · autre AZ",
          ec="#3B48CC", icon_size=5.0, title_size=7.7, body_size=5.7)

# EFS partage
add_rect("cards", 35.0, 15.2, 68.0, 5.9, fill=LIGHT_PURPLE, stroke=PURPLE,
         sw=1.5, radius=8)
add_icon("efs.png", 38.7, 18.15, 4.3)
add_text(42.0, 19.30, "Amazon EFS partagé · /mnt/efs", 7.3, NAVY, bold=True,
         ha="left", w=52)
add_text(42.0, 17.05,
         "Mount targets dans les 2 AZ · NFS 2049 · chiffré au repos",
         6.0, INK, ha="left", w=56)

# Colonne exploitation / observabilite / identite
add_text(126.5, 66.8, "Exploitation & services managés", 9.2, NAVY,
         bold=True, ha="left", w=38)
add_hcard(126.5, 50.5, 39.5, 13.5, "systems-manager.png",
          "AWS Systems Manager",
          "Session Manager · sans bastion\nport 22 fermé · CloudTrail",
          ec=PURPLE, fc=LIGHT_PURPLE, icon_size=7.2, title_size=8.6,
          body_size=6.0)
add_hcard(126.5, 32.0, 39.5, 13.5, "cloudwatch.png",
          "CloudWatch + SNS",
          "Dashboard · alarmes · logs WAF\nmétriques ALB/ASG/RDS → e-mail",
          ec="#C9256A", fc="#FDF1F6", icon_size=7.2, title_size=8.6,
          body_size=5.85)

add_rect("cards", 126.5, 13.8, 39.5, 15.4, fill=WHITE, stroke=BORDER,
         sw=1.4, radius=8)
add_text(146.25, 27.4, "Identité, images & secrets", 8.4, NAVY, bold=True,
         w=32)
for cx, ic, lab in ((134.0, "iam.png", "IAM (rôle)"),
                    (146.25, "ecr.png", "Amazon ECR"),
                    (158.5, "parameter-store.png", "SSM SecureString")):
    add_icon(ic, cx, 22.4, 4.7)
    add_text(cx, 19.05, lab, 6.0, INK, bold=True, w=13.5)
add_text(146.25, 16.15, "images sha-<commit> · state S3 distant", 5.75,
         MUTED, w=34)

# -----------------------------------------------------------------------------
# Flux numerotes
# -----------------------------------------------------------------------------
# 1, 2 : Client -> Route 53 -> WAF
add_edge([(15.0, 77.85), (19.8, 77.85)], NAVY)
add_step(17.5, 79.6, "1")
add_edge([(35.0, 77.85), (39.8, 77.85)], NAVY)
add_step(37.5, 79.6, "2")

# 5 : branche statique Client -> CloudFront (polyline)
add_edge([(8.5, 85.1), (8.5, 87.2), (80.5, 87.2), (80.5, 85.1)], "#5A45B8")
add_step(62.0, 87.2, "5", color="#5A45B8")

# CloudFront -> S3 (OAC)
add_edge([(88.0, 77.85), (92.8, 77.85)], GREEN)
add_pill(90.4, 79.65, "OAC", GREEN, size_pt=6.0)

# 3 : WAF -> ALB
add_edge([(52.5, 70.55), (57.8, 59.35)], RED, lw=1.9)
add_step(54.6, 65.2, "3", color=RED)

# 4a / 4b : ALB -> EC2 (HTTP 80)
add_edge([(46.0, 47.15), (29.0, 38.45)], ORANGE, lw=1.8)
add_step(38.6, 43.6, "4a", color=ORANGE)
add_pill(34.6, 45.2, "HTTP :80", ORANGE, size_pt=5.9)
add_edge([(91.0, 47.15), (107.5, 38.45)], ORANGE, lw=1.8)
add_step(98.7, 43.6, "4b", color=ORANGE)
add_pill(104.6, 45.2, "HTTP :80", ORANGE, size_pt=5.9)

# 6a / 6b : EC2 -> RDS (5432)
add_edge([(35.45, 30.2), (38.85, 30.2)], RED, lw=1.4)
add_step(37.15, 32.3, "6a", color=RED, r=0.72, size_pt=6.3)
add_pill(37.15, 28.55, "5432", RED, size_pt=5.5)
add_edge([(100.55, 30.2), (97.15, 30.2)], RED, lw=1.4)
add_step(98.85, 32.3, "6b", color=RED, r=0.72, size_pt=6.3)
add_pill(98.85, 28.55, "5432", RED, size_pt=5.5)

# Replication synchrone RDS Primary <-> Standby
add_edge([(64.1, 31.3), (71.9, 31.3)], "#3B48CC", lw=1.3, dashed=True,
         double=True)
add_pill(68.0, 34.0, "réplication\nsynchrone", "#3B48CC", size_pt=5.2,
         bg="#F7F7FF", bold=False)

# EC2 <-> EFS (NFS 2049)
add_edge([(28.2, 25.75), (39.0, 21.15)], PURPLE, lw=1.2, dashed=True)
add_pill(32.8, 23.65, "NFS", PURPLE, size_pt=5.4)
add_edge([(107.8, 25.75), (99.0, 21.15)], PURPLE, lw=1.2, dashed=True)
add_pill(103.8, 23.65, "NFS", PURPLE, size_pt=5.4)

# 7 : SSM Session Manager -> EC2
add_edge([(126.35, 54.0), (116.75, 36.4)], PURPLE, lw=1.35, dashed=True)
add_step(121.8, 45.66, "7", color=PURPLE, r=0.8, size_pt=7.2)
add_pill(122.4, 48.4, "session SSM", PURPLE, size_pt=5.4)

# 8 : metriques / logs -> CloudWatch
add_edge([(122.1, 43.6), (126.35, 40.0)], "#C9256A", lw=1.3, dashed=True)
add_step(123.4, 42.8, "8", color="#C9256A", r=0.78, size_pt=7.2)

# Identite / images / secrets -> instances
add_edge([(126.35, 18.4), (116.75, 27.4)], MUTED, lw=1.2, dashed=True)
add_pill(121.3, 22.65, "pull ECR / secrets", MUTED, size_pt=5.2, bold=False)

# -----------------------------------------------------------------------------
# Titre, pied de page, legende
# -----------------------------------------------------------------------------
add_text(W / 2, 92.2,
         "SAA-C03 — Scalable Web Application with ALB and Auto Scaling",
         18, NAVY, bold=True, w=150)
add_text(W / 2, 89.4,
         "Architecture EC2 · Région us-east-1 · 2 Availability Zones · 100 % Terraform (hors achat du domaine) · AWS WAF · ALB · Auto Scaling · RDS PostgreSQL Multi-AZ",
         8.9, MUTED, w=155)

# Ligne de separation
add_vertex("containers", "",
           f"rounded=0;whiteSpace=wrap;html=1;fillColor={BORDER};"
           "strokeColor=none;",
           px(2.0), py(10.6), px(164.0), 1.2)

add_text(2.2, 8.65,
         "Flux : 1 DNS Route 53 (Alias A + health check) → 2 AWS WAF → 3 ALB HTTPS 443 (HTTP 80 → 301) → 4a/4b Target Group /health → EC2 privées (ASG min 2 / max 4, 2 AZ) → 6a/6b RDS PostgreSQL Multi-AZ (5432) · EFS (2049)",
         6.75, NAVY, bold=True, ha="left", w=160)
add_text(2.2, 6.55,
         "Statique : 5 CloudFront → S3 privé (OAC)  ·  Ops : 7 SSM Session Manager (sans port 22)  ·  Observabilité : 8 CloudWatch + SNS  ·  Identité : rôle IAM instance, images ECR sha-<commit>, secrets SSM, state Terraform S3",
         6.6, INK, ha="left", w=163)
add_text(2.2, 4.45,
         "Région us-east-1 · VPC 10.0.0.0/16 · 2 AZ · 1 NAT Gateway par AZ · NACLs et Security Groups explicites · chiffrement au repos · aucune ressource créée à la main hors achat du domaine · pas de Redis",
         6.6, INK, ha="left", w=163)
add_text(2.2, 2.15,
         "Icônes AWS Architecture Icons · source éditable : docs/architecture.drawio · généré par docs/generate_drawio.py",
         6.2, MUTED, ha="left", w=120)

# -----------------------------------------------------------------------------
# Emission dans l'ordre des couches (z-order)
# -----------------------------------------------------------------------------
for layer in ("containers", "cards", "edges", "icons", "texts", "overlays"):
    for item in _layers[layer]:
        if layer == "edges":
            cell, geom = item
            el = ET.SubElement(root, "mxCell", cell)
            el.append(geom)
        else:
            cell, x_left, y_top, w_px, h_px = item
            el = ET.SubElement(root, "mxCell", cell)
            ET.SubElement(el, "mxGeometry", {
                "x": f"{x_left:.1f}", "y": f"{y_top:.1f}",
                "width": f"{w_px:.1f}", "height": f"{h_px:.1f}",
                "as": "geometry",
            })

ET.indent(mxfile, space="  ")
xml_bytes = ET.tostring(mxfile, encoding="utf-8", xml_declaration=True)
OUT.write_bytes(xml_bytes)
print(f"Diagramme draw.io genere : {OUT} ({len(xml_bytes)} octets, {_id} cellules)")
