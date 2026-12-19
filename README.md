# SAA-C03 — Scalable Web Application with ALB and Auto Scaling

Projet de fin de formation réalisé pour l'obtention du voucher **AWS Certified Solutions Architect – Associate (SAA-C03)** via la plateforme **Manara**.

> **Sujet imposé :** *Scalable Web Application with ALB and Auto Scaling*  
> **Architecture :** basée sur EC2  
> **Région :** `us-east-1`  
> **Infrastructure :** 100 % Terraform (aucune ressource créée à la main, hors achat du nom de domaine)

> **Statut au 19/12/2026 :** infrastructure déployée et validée (`smoke-test` complet OK, preuve
> [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt)), puis **détruite** pour maîtriser
> les coûts. Elle a été redéployée avec `terraform apply` pour l'enregistrement de la vidéo de
> démonstration (section 11), puis détruite à nouveau après soumission.

![Diagramme d'architecture](docs/architecture.png)

*Diagramme versionné : [`docs/architecture.png`](docs/architecture.png) — **style AWS Architecture Icons officielles** (icônes dans [`docs/icons/aws/`](docs/icons/aws/)), flux numérotés 1 → 8, conteneurs VPC / 2 Availability Zones / sous-réseaux — **version éditable draw.io : [`docs/architecture.drawio`](docs/architecture.drawio)** (ouvrir sur [app.diagrams.net](https://app.diagrams.net) ou importer dans **Lucidchart** via *New → Import documents*, gratuit ; l'édition d'un document importé nécessite un plan payant) — sources reproductibles : [`docs/generate_architecture.py`](docs/generate_architecture.py) (PNG) et [`docs/generate_drawio.py`](docs/generate_drawio.py) (draw.io).*

---

## 1. Contexte et objectif Manara

Ce dépôt démontre la capacité à concevoir, sécuriser, déployer et exploiter une application web
**haute disponibilité, scalable et observable** sur AWS, avec une architecture **EC2** :

- un **VPC Multi-AZ** (2 AZ) avec sous-réseaux publics/privés, NAT Gateway, tables de routage,
  Security Groups et **NACLs explicites** ;
- un **Application Load Balancer (ALB)** public en HTTPS, protégé par **AWS WAF** ;
- un **Auto Scaling Group** d'instances EC2 privées derrière l'ALB (Launch Template + politiques
  de scaling *target tracking*) ;
- une base **Amazon RDS PostgreSQL Multi-AZ** (remplace la base Neon externe) ;
- **CloudFront + S3 (OAC)** pour les assets statiques ;
- **Route 53 + ACM** pour le nom de domaine, le certificat TLS et l'enregistrement Alias ;
- **Systems Manager Session Manager** comme accès d'exploitation sans bastion ni port 22 ;
- **CloudWatch + SNS** pour les dashboards, alarmes et notifications ;
- **EFS**, **ECR**, **IAM** et **state Terraform distant S3**.

La vidéo de démonstration est référencée dans la section
[11. Démonstration vidéo](#11-démonstration-vidéo).

---

## 2. Couverture du sujet SAA-C03

| Exigence du sujet | Implémentation dans ce dépôt | Fichier(s) Terraform |
|---|---|---|
| VPC public & privé sur 2 AZ | VPC `10.0.0.0/16`, 2 sous-réseaux publics, 2 privés, IGW, 2 NAT Gateway (une par AZ), route tables dédiées, endpoint gateway S3 | `terraform/network.tf` |
| NACLs | NACL publique explicite (80/443 entrants, éphémères, DNS VPC) et NACL privée explicite (VPC → app/RDS/EFS, sorties HTTPS via NAT), associées aux sous-réseaux | `terraform/nacls.tf` |
| Security Groups | SG par couche : ALB (80/443 public), app (80 depuis ALB uniquement), RDS (5432 depuis app uniquement), EFS (2049 depuis app) | `terraform/security-groups.tf` |
| EC2 + ASG | Launch Template Ubuntu 24.04 (IMDSv2, EBS chiffré), ASG sur les 2 sous-réseaux privés, min 2 / max 4, `instance_refresh` rolling | `terraform/compute.tf` |
| Scaling policies | Target tracking CPU ASG (60 %) et `ALBRequestCountPerTarget` (1000 req/cible) | `terraform/compute.tf` |
| ALB + listener rules + health checks | ALB public multi-AZ, Target Group HTTP `/health`, listener HTTP 80 → redirection 301 HTTPS, listener HTTPS 443 TLS 1.3, `drop_invalid_header_fields` | `terraform/alb.tf` |
| WAF (OWASP Top 10) | AWS WAF régional associé à l'ALB : `AWSManagedRulesCommonRuleSet`, `AWSManagedRulesKnownBadInputsRuleSet`, `AWSManagedRulesSQLiRuleSet` + logs CloudWatch | `terraform/waf.tf` |
| CloudFront (cache assets statiques) | Distribution CloudFront + OAC vers bucket S3 privé (chiffrement SSE-S3, versioning, cycle de vie, accès public bloqué) | `terraform/s3-cloudfront.tf` |
| RDS Multi-AZ | RDS PostgreSQL Multi-AZ, sous-réseaux privés, chiffrement au repos, backups automatiques 1 jour (limite du plan AWS Free ; 7 jours en plan Paid), logs PostgreSQL/upgrade, failover automatique | `terraform/rds.tf` |
| Route 53 + ACM + HTTPS | Certificat ACM validé par DNS, enregistrement Alias A vers l'ALB (`evaluate_target_health = true`), health check HTTPS + alarme | `terraform/acm-route53.tf` |
| Systems Manager | Agent SSM installé par `user_data`, rôle IAM `AmazonSSMManagedInstanceCore`, sessions via `scripts/ssm-connect.ps1`, aucun port 22 ouvert | `terraform/compute.tf`, `terraform/user_data/app-bootstrap.sh.tpl` |
| CloudWatch + SNS | Dashboard ALB/ASG/EFS/RDS, alarmes 5XX, unhealthy hosts, latence p90, CPU ASG, CPU RDS, stockage RDS, health check Route 53, notifications SNS e-mail | `terraform/monitoring.tf` |
| State distant S3 | Backend S3 chiffré + verrouillage natif S3 (`use_lockfile`), clé dédiée au projet | `terraform/backend.tf` |
| Secrets en SSM SecureString | Mot de passe RDS, `DATABASE_URL` et `JWT_SECRET` générés dans Terraform et stockés en `SecureString`, lus par l'instance via son rôle IAM | `terraform/rds.tf` |
| Images taguées `sha-<commit>` | Exemple tfvars et lifecycle ECR basé sur le préfixe `sha-`, jamais `:latest` | `terraform/ecr.tf`, `terraform/terraform.tfvars.example` |
| Pas de Redis | Aucun cache Redis dans l'architecture | — |

### Services non retenus ou optionnels

- **Redis / ElastiCache** : volontairement absent (contrainte du projet).
- **Bastion SSH / EC2 Instance Connect Endpoint** : conservés dans le code mais **désactivés par défaut** ;
  l'accès se fait uniquement par SSM Session Manager (pas de clé SSH, pas de port 22).
- **WAF sur CloudFront** : le WAF est associé à l'ALB (`scope = REGIONAL`), conformément à la demande.
  CloudFront ne sert que les assets statiques depuis S3 via OAC.

---

## 3. Architecture

> **Diagramme :** rendu [`docs/architecture.png`](docs/architecture.png) (icônes AWS officielles, cartes de services, VPC / AZ / sous-réseaux, flux numérotés) · source éditable draw.io [`docs/architecture.drawio`](docs/architecture.drawio) · générateurs [`docs/generate_architecture.py`](docs/generate_architecture.py) et [`docs/generate_drawio.py`](docs/generate_drawio.py).

### 3.1 Vue d'ensemble

```text
Internet
   │
   ├── Route 53 (Alias A + health check HTTPS)
   │        │
   │        ▼
   │   AWS WAF (CommonRuleSet + KnownBadInputs + SQLi)
   │        │
   │        ▼
   │   Application Load Balancer public (HTTPS 443, HTTP 80 → 301)
   │        │
   │        ▼  HTTP :80
   │   Auto Scaling Group (EC2 privées, 2 AZ, min 2 / max 4)
   │        ├──► RDS PostgreSQL Multi-AZ (5432, SG applicatif uniquement)
   │        ├──► Amazon EFS (/mnt/efs, NFS 2049)
   │        └──► NAT Gateway de l'AZ → ECR / SSM / S3 / mises à jour
   │
   └── CloudFront (CDN HTTPS) ──► S3 privé (OAC) — assets statiques

Exploitation : SSM Session Manager (sans bastion, sans port 22)
Observabilité : CloudWatch (dashboard + alarmes) ──► SNS (e-mail)
Secrets : SSM Parameter Store SecureString (db-password, database-url, jwt-secret)
```

### 3.2 Plan d'adressage

| Élément | CIDR / valeur | AZ | Rôle |
|---|---|---|---|
| VPC | `10.0.0.0/16` | — | Réseau principal |
| Sous-réseau public 1 | `10.0.1.0/24` | `us-east-1a` | ALB, NAT Gateway 1 |
| Sous-réseau public 2 | `10.0.2.0/24` | `us-east-1b` | ALB, NAT Gateway 2 |
| Sous-réseau privé 1 | `10.0.11.0/24` | `us-east-1a` | EC2 app, mount target EFS, RDS primary |
| Sous-réseau privé 2 | `10.0.12.0/24` | `us-east-1b` | EC2 app, mount target EFS, RDS standby |

- Route publique : `0.0.0.0/0` → Internet Gateway.
- Route privée : `0.0.0.0/0` → NAT Gateway de la même AZ.
- Endpoint gateway S3 : le trafic S3 des instances privées ne passe pas par le NAT.
- NACL publique et NACL privée : règles `allow` numérotées, deny implicite final.

### 3.3 Flux principaux

1. **Utilisateur → Route 53** : résolution DNS de `domain_name` vers l'ALB (Alias A).
2. **Route 53 → WAF → ALB** : requête HTTPS 443 inspectée par les règles managées WAF.
3. **ALB → EC2 privées** : répartition sur les instances saines des 2 AZ (Target Group `/health`).
4. **EC2 → RDS PostgreSQL** : port 5432 autorisé uniquement depuis le Security Group applicatif.
5. **EC2 → EFS** : NFS 2049 pour le stockage partagé persistant (`/mnt/efs`).
6. **EC2 → NAT → services AWS** : SSM, ECR, CloudWatch, S3, mises à jour OS.
7. **Utilisateur → CloudFront → S3** : diffusion des assets statiques avec cache et OAC.
8. **Admin → SSM Session Manager** : session shell sur une instance privée, sans bastion ni clé.
9. **Métriques → CloudWatch → SNS** : alarmes et notifications par e-mail.

---

## 4. Arborescence du dépôt

```text
saa-project/
├── README.md                          # Ce document (orienté Manara)
├── .gitignore                         # Exclut tfstate, tfvars, logs, clés...
├── docs/
│   ├── architecture.png               # Diagramme d'architecture versionné (style AWS, icônes officielles)
│   ├── architecture.drawio            # Version éditable draw.io (icônes AWS embarquées, importable dans Lucidchart)
│   ├── generate_architecture.py       # Générateur du diagramme PNG
│   ├── generate_drawio.py             # Générateur de la source draw.io
│   └── icons/aws/                     # 17 icônes AWS Architecture Icons (PNG officielles)
├── scripts/
│   ├── bootstrap-state.ps1            # Création/config du bucket S3 de state
│   ├── init.ps1 / plan.ps1 / apply.ps1 / destroy.ps1
│   ├── ssm-connect.ps1                # Session SSM sur une instance de l'ASG
│   ├── test-failover.ps1              # Test de remplacement d'une instance ASG
│   └── smoke-test.ps1                 # Contrôles post-déploiement (HTTPS, WAF, RDS, NACL, SSM, ASG)
└── terraform/
    ├── versions.tf, providers.tf, main.tf, locals.tf, variables.tf
    ├── backend.tf, backend.tf.example
    ├── network.tf                     # VPC, subnets, IGW, NAT, route tables, endpoint S3
    ├── nacls.tf                       # NACLs publiques et privées explicites
    ├── security-groups.tf             # SG ALB, app, RDS, EFS, bastion/EIC optionnels
    ├── alb.tf                         # ALB, Target Group, listeners HTTP/HTTPS
    ├── waf.tf                         # WAF Web ACL + association ALB + logs
    ├── rds.tf                         # RDS PostgreSQL Multi-AZ + SSM SecureString
    ├── acm-route53.tf                 # ACM, validation DNS, Alias A, health check
    ├── compute.tf                     # IAM, AMI, Launch Template, ASG, scaling policies
    ├── efs.tf, ecr.tf, s3-cloudfront.tf
    ├── monitoring.tf                  # SNS, alarmes, dashboard CloudWatch
    ├── outputs.tf
    ├── terraform.tfvars.example       # Exemple sans secrets
    └── user_data/
        └── app-bootstrap.sh.tpl       # Bootstrap EC2 (nginx, Docker, EFS, SSM, secrets)
```

---

## 5. Prérequis

- **Terraform ≥ 1.10** (testé avec Terraform 1.17.1 ; `use_lockfile` requiert ≥ 1.10)
- **AWS CLI v2** configurée (`aws sts get-caller-identity` doit retourner le bon compte)
- Un compte AWS avec les droits de création : VPC, EC2, ELB, WAFv2, RDS, Route 53, ACM,
  IAM, EFS, S3, CloudFront, CloudWatch, SNS, ECR, SSM
- Un **nom de domaine** pour la conformité complète Route 53 + ACM + HTTPS
  (voir [7. Domaine, Route 53, ACM et HTTPS](#7-domaine-route-53-acm-et-https))
- Une adresse e-mail pour recevoir les alertes SNS (optionnel mais recommandé)
- **Aucune clé SSH nécessaire** : l'exploitation passe par SSM Session Manager

> **Coût :** l'architecture complète (2 NAT Gateway, ALB, WAF, 2 EC2, RDS Multi-AZ, EFS,
> CloudFront, Route 53 health check) coûte de l'ordre de **150–220 $/mois** en on-demand.
> Pensez à `terraform destroy` après la démonstration.

---

## 6. Démarrage rapide

### 6.1 State distant S3 (une seule fois)

Le backend S3 est déjà configuré dans `terraform/backend.tf` avec une **clé dédiée** au projet :
`saa-project/dev/terraform.tfstate` (à ne jamais partager avec l'ancien projet).

Si le bucket de state n'existe pas encore sur votre compte :

```powershell
cd C:\chemin\vers\saa-project
.\scripts\bootstrap-state.ps1
```

Sinon, adaptez `bucket` et `key` dans `terraform/backend.tf` puis passez à l'étape suivante.

### 6.2 Configuration

```powershell
cd terraform
Copy-Item terraform.tfvars.example terraform.tfvars
notepad terraform.tfvars
```

Variables à personnaliser au minimum :

```hcl
aws_region   = "us-east-1"
project_name = "saa-webapp"
environment  = "dev"

# Domaine (obligatoire pour la conformité Route 53 + ACM + HTTPS)
domain_name       = "app.mondomaine.tld"
route53_zone_name = "mondomaine.tld"   # si sous-domaine ; sinon laisser vide
# hosted_zone_id  = "Z..."             # si zone existante déjà connue

alarm_email = "votre.email@example.com"

# Images ECR taguées sha-<commit> (laisser vide pour la page de démo statique)
# frontend_image = "123456789012.dkr.ecr.us-east-1.amazonaws.com/saa-webapp-dev/frontend:sha-abc1234"
# backend_image  = "123456789012.dkr.ecr.us-east-1.amazonaws.com/saa-webapp-dev/backend:sha-abc1234"
```

> **Aucun secret dans `terraform.tfvars`** : le mot de passe RDS, `DATABASE_URL` et
> `JWT_SECRET` sont générés par Terraform et écrits dans SSM Parameter Store en
> `SecureString`. `terraform.tfvars` est ignoré par `.gitignore`.

### 6.3 Déploiement

```powershell
terraform init
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
terraform output
```

Ou via les scripts fournis :

```powershell
cd C:\chemin\vers\saa-project
.\scripts\init.ps1
.\scripts\plan.ps1
.\scripts\apply.ps1
```

> Le déploiement complet prend **20 à 35 minutes** : RDS Multi-AZ, validation ACM par DNS
> et création des instances EC2 sont les étapes les plus longues. La validation ACM peut
> rester `PENDING_VALIDATION` quelques minutes après la création des enregistrements DNS.

### 6.4 Vérification post-déploiement

```powershell
.\scripts\smoke-test.ps1
```

Ce script contrôle sans rien modifier :

- l'URL publique et le code HTTP 200 ;
- la redirection HTTP → HTTPS et la validité HTTPS du domaine ;
- le blocage WAF d'une requête SQLi (attendu : `403`) ;
- RDS Multi-AZ actif, non public, chiffré ;
- les associations des NACLs publique et privée ;
- les paramètres SSM `SecureString` ;
- l'ASG avec ≥ 2 instances `InService` réparties sur 2 AZ.

---

## 7. Domaine, Route 53, ACM et HTTPS

L'achat d'un nom de domaine est une action **manuelle** (paiement + informations de contact
chez le registrar) ; tout le reste est automatisé par Terraform.

> **Domaine retenu pour ce projet :** `ajit9esser.online`, acheté chez **Namecheap** (option B
> ci-dessous). La zone hébergée publique est créée par Terraform
> (`create_hosted_zone = true`) ; les serveurs de noms retournés par
> `terraform output route53_name_servers` ont été reportés chez Namecheap.
> Après un `terraform destroy`, la zone Route 53 est supprimée : un nouveau déploiement crée
> une nouvelle zone avec de nouveaux serveurs de noms, à reporter à nouveau chez le registrar
> pour que la validation ACM et le HTTPS fonctionnent.

### Étape 1 — Acheter le domaine

- **Option A (recommandée) :** acheter le domaine chez **Route 53 Registrar** (console AWS →
  Route 53 → Registered domains). AWS crée automatiquement une zone hébergée publique associée.
- **Option B :** acheter chez un autre registrar (Namecheap, OVH, etc.) et gérer les serveurs
  de noms (NS) vers Route 53.

### Étape 2 — Déclarer le domaine dans Terraform

| Situation | Variables à renseigner |
|---|---|
| Domaine apex acheté chez Route 53 (zone existante `mondomaine.tld`) | `domain_name = "mondomaine.tld"` — la zone est retrouvée par nom via `data.aws_route53_zone` |
| Sous-domaine `app.mondomaine.tld` avec zone existante `mondomaine.tld` | `domain_name = "app.mondomaine.tld"`, `route53_zone_name = "mondomaine.tld"` |
| Zone existante dont vous connaissez l'ID | `domain_name = "..."`, `hosted_zone_id = "Z..."` |
| Aucune zone existante (domaine chez un autre registrar) | `domain_name = "..."`, `create_hosted_zone = true` puis reporter les `name_servers` retournés par `terraform output route53_name_servers` chez le registrar |

### Étape 3 — Automatisation Terraform

1. `aws_acm_certificate` demande un certificat pour `domain_name` en validation DNS (région `us-east-1`).
2. `aws_route53_record.cert_validation` crée l'enregistrement CNAME de validation.
3. `aws_acm_certificate_validation` attend que le certificat soit `ISSUED`.
4. `aws_lb_listener.https` (443, TLS 1.3) utilise ce certificat ; le listener HTTP 80 redirige en `301` vers HTTPS.
5. `aws_route53_record.app_alias` crée l'enregistrement **Alias A** vers l'ALB avec `evaluate_target_health = true`.
6. `aws_route53_health_check.app` crée un health check HTTPS `/health` ; l'alarme CloudWatch
   `route53-health` alerte via SNS en cas d'échec.

> Sans `domain_name`, l'infrastructure reste déployable en HTTP simple (pratique pour un premier
> test), mais la conformité complète du sujet exige `domain_name` + Route 53 + ACM + HTTPS.

---

## 8. Base de données RDS PostgreSQL Multi-AZ

- **Moteur :** PostgreSQL 16 (`db_engine_version`), classe `db.t3.micro` par défaut.
- **Haute disponibilité :** `multi_az = true` — instance primaire + standby synchronisée dans
  une autre AZ, bascule automatique.
- **Réseau :** sous-réseaux privés uniquement (`publicly_accessible = false`),
  Security Group RDS autorisant le port 5432 **uniquement depuis le SG des instances**.
- **Sécurité :** chiffrement au repos, sauvegardes automatiques 1 jour (limite du plan AWS Free ; 7 jours en plan Paid), logs PostgreSQL et upgrade
  exportés vers CloudWatch Logs.
- **Secrets :** Terraform génère le mot de passe et le secret JWT, puis crée trois paramètres
  SSM `SecureString` :

| Paramètre SSM | Contenu |
|---|---|
| `/saa-webapp/dev/db-password` | Mot de passe maître RDS |
| `/saa-webapp/dev/database-url` | `postgresql://appadmin:<password>@<rds-endpoint>:5432/appdb?sslmode=require` |
| `/saa-webapp/dev/jwt-secret` | Secret de signature JWT |

Le `user_data` (`terraform/user_data/app-bootstrap.sh.tpl`) lit `database-url` et `jwt-secret`
au démarrage avec le rôle IAM de l'instance, sans aucune valeur sensible dans le Launch Template,
`terraform.tfvars`, le dépôt git ou les logs.

### Brancher l'application existante

1. Pousser les images `frontend` et `backend` vers ECR avec un tag `sha-<commit>` :

   ```powershell
   $tag = "sha-$((git rev-parse --short HEAD))"
   docker tag mon-frontend:local "$ecr/frontend:$tag"
   docker push "$ecr/frontend:$tag"
   ```

2. Renseigner `frontend_image` et `backend_image` dans `terraform.tfvars`.
3. Appliquer : `terraform apply` (mise à jour du Launch Template + rolling refresh de l'ASG).
4. Appliquer les migrations Prisma depuis le poste (ou une tâche ponctuelle) en lisant
   `DATABASE_URL` dans SSM :

   ```powershell
   $dbUrl = aws ssm get-parameter --name /saa-webapp/dev/database-url --with-decryption `
     --query Parameter.Value --output text --region us-east-1
   $env:DATABASE_URL = $dbUrl
   Push-Location ..\app\backend   # dossier de l'application existante
   npx prisma migrate deploy
   Pop-Location
   Remove-Item Env:DATABASE_URL
   ```

   Remarque : le dépôt SAA ne contient que l'infrastructure ; l'application peut rester dans
   son dépôt d'origine. Sans images fournies, les instances servent une page de démonstration
   statique qui affiche l'ID d'instance et l'AZ (utile pour prouver la répartition Multi-AZ).

---

## 9. Sécurité

- **WAF :** règles managées AWS `CommonRuleSet`, `KnownBadInputsRuleSet`, `SQLiRuleSet`
  associées à l'ALB, journaux WAF dans CloudWatch Logs (rétention 14 jours).
- **NACLs explicites :**
  - publique : ingress TCP 80/443 depuis `0.0.0.0/0`, retours éphémères 1024–65535 ; egress DNS VPC, 80/443, éphémères ;
  - privée : ingress TCP 22/80/5432/2049 depuis `10.0.0.0/16` et retours éphémères TCP 1024–65535
    depuis `0.0.0.0/0` (réponses Internet via NAT : l'IP source est celle du serveur distant) ; egress
    DNS VPC, 80/443 vers Internet (NAT), 5432/2049 dans le VPC, éphémères.
- **Security Groups :** autorisations par Security Group source, pas de `0.0.0.0/0` sur les
  instances, RDS ou EFS.
- **Instances privées :** aucune IP publique, pas de port 22 ouvert, IMDSv2 obligatoire,
  volumes EBS chiffrés.
- **SSM Session Manager :** remplace le bastion ; rôle IAM minimal, sessions tracées dans CloudTrail.
- **Secrets :** SSM Parameter Store `SecureString`, aucune valeur secrète dans git/tfvars/state versionné.
- **S3 :** accès public bloqué, SSE-S3, versioning, politique limitée au service CloudFront via OAC.
- **EFS :** chiffré au repos, NFS limité au SG applicatif.
- **RDS :** privé, chiffré, Multi-AZ, SG dédié.
- **ALB :** `drop_invalid_header_fields = true`, TLS 1.3, redirection HTTP → HTTPS.
- **IAM :** rôle d'instance dédié (SSM, CloudWatch, ECR, S3, EFS, paramètres SSM du projet),
  aucune clé d'accès statique.

---

## 10. Exploitation, scaling et observabilité

### Accès aux instances (SSM)

```powershell
.\scripts\ssm-connect.ps1 -List          # liste les instances de l'ASG
.\scripts\ssm-connect.ps1               # ouvre une session interactive
.\scripts\ssm-connect.ps1 -Index 1      # choisit la 1re instance
```

### Tests de démonstration

| Test | Commande / action | Résultat attendu |
|---|---|---|
| Répartition Multi-AZ | Rafraîchir l'URL plusieurs fois | ID d'instance et AZ alternent entre `us-east-1a` et `us-east-1b` |
| Redirection HTTPS | `curl -I http://<domaine>` | `301` vers `https://<domaine>` |
| WAF | `curl -i "<url>/?id=1%27%20OR%20%271%27%3D%271"` | `403 Forbidden` |
| Remplacement d'instance | `.\scripts\test-failover.ps1` | ASG recrée une instance, retour à 2 `InService` |
| Failover RDS | `aws rds reboot-db-instance --db-instance-identifier saa-webapp-dev-pg --force-failover` | Bascule sur le standby, endpoint inchangé, Multi-AZ toujours actif |
| SSM Session Manager | `.\scripts\ssm-connect.ps1` | Shell sur une instance privée sans port 22 |
| Dashboard CloudWatch | `terraform output cloudwatch_dashboard_url` | Métriques ALB, ASG, EFS, RDS |
| Alarme SNS | Confirmer l'e-mail d'abonnement SNS | Réception des alertes |

### Résultats obtenus — déploiement du 18/12/2026

| Contrôle | Résultat observé | Preuve |
|---|---|---|
| Domaine + DNS | `ajit9esser.online` acheté chez Namecheap, zone Route 53 déléguée et propagée | `terraform output route53_name_servers` |
| Application HTTPS | `https://ajit9esser.online` → `200` ; redirection HTTP → HTTPS `301` | [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt) |
| WAF | Requête SQLi bloquée → `403` | [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt) |
| RDS PostgreSQL | Multi-AZ `true`, non public, chiffré au repos, PostgreSQL 16.13 (`us-east-1b`) | [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt) |
| NACLs | publique : 2 associations / 10 règles ; privée : 2 associations / 14 règles | [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt) |
| SSM Parameter Store | 3 paramètres `SecureString` : `/saa-webapp/dev/database-url`, `db-password`, `jwt-secret` | [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt) |
| Auto Scaling Group | 2 instances `InService`, réparties sur `us-east-1a` et `us-east-1b` | [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt) |
| Migrations Prisma | 3 migrations appliquées via SSM : `init`, `ajout_mot_de_passe`, `creneau_debut_fin` | [`docs/preuves/prisma-migrate.txt`](docs/preuves/prisma-migrate.txt) |
| Données de démonstration | Seed exécuté ; `/api/offres-match` renvoie les offres créées | réponse API du 18/12/2026 |
| Smoke test complet | **`=== Tous les controles sont OK ===`** | [`docs/preuves/smoke-test.txt`](docs/preuves/smoke-test.txt) |

> **Preuves :** les identifiants de compte AWS et d'utilisateur IAM sont masqués dans les extraits versionnés.

> **Incident résolu pendant le déploiement :** les instances privées n'avaient pas de retour
> Internet via les NAT Gateways (timeouts `apt-get` et agent SSM) car la NACL privée
> n'autorisait les ports éphémères que depuis `10.0.0.0/16`. Or le retour NAT conserve l'IP
> source du serveur distant : la règle ingress 140 a été corrigée en `0.0.0.0/0`
> (commit `d32d737`), puis les instances ont été remplacées.

> **Après validation**, l'infrastructure a été détruite (`terraform destroy`) afin d'arrêter la
> facturation. Le bucket S3 du state (`webapp-ha-tfstate-mehdiamellah`) est conservé, ainsi que
> le dépôt GitHub. La vidéo de démonstration a été enregistrée après un redéploiement dédié
> (section 11).

### Auto Scaling

- **Target tracking CPU** : cible 60 % de CPU moyenne ASG.
- **Target tracking requêtes** : 1000 requêtes ALB par cible.
- Taille min 2 / désirée 2 / max 4, réparties sur les 2 AZ privées.
- `instance_refresh` en stratégie `Rolling` (min 50 % sain, warmup 120 s) lors d'un changement
  de Launch Template.

---

## 11. Démonstration vidéo

> **Lien vidéo :** [YouTube — SAA-C03 – Scalable Web Application with ALB and Auto Scaling](https://youtu.be/d35ZzWDBeYg) *(Non répertorié)*

La vidéo (5 min 10 s, en anglais, sans diapositives) présente l'architecture, le code Terraform
et une démonstration live de l'application et de l'infrastructure AWS.

---

## 12. Nettoyage

```powershell
cd C:\chemin\vers\saa-project
.\scripts\destroy.ps1
```

- `db_skip_final_snapshot = true` et `deletion_protection = false` par défaut pour un lab :
  pensez à les durcir en production.
- `s3_force_destroy = true` et `force_delete = true` sur ECR permettent un destroy complet.
- Vérifiez ensuite dans la console qu'aucune ressource facturable ne reste (NAT Gateway, RDS, ALB, EIP).
- Si vous avez créé une zone Route 53 hébergée via Terraform, `destroy` la supprime : conservez
  éventuellement le domaine enregistré chez le registrar. Les serveurs de noms de la zone
  supprimée restent configurés chez Namecheap jusqu'à ce qu'ils soient remplacés lors d'un
  redéploiement.
- Le bucket S3 du state (`webapp-ha-tfstate-mehdiamellah`) n'est pas géré par Terraform : il
  survit au `destroy` (coût négligeable) et permet un redéploiement ultérieur.

> **Historique :** déployée et validée le 18/12/2026 (`smoke-test` OK), l'infrastructure a été
> détruite le même jour pour arrêter la facturation. Elle a été recréée le 19/12/2026 pour
> enregistrer la vidéo de démonstration, puis détruite à nouveau après soumission.

---

## 13. Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `terraform init` échoue sur le backend S3 | Bucket absent ou mauvais nom | Lancer `.\scripts\bootstrap-state.ps1` ou corriger `backend.tf` |
| ACM reste `PENDING_VALIDATION` | Zone Route 53 introuvable, mauvais NS ou zone recréée après destroy | Vérifier `route53_zone_name` / `hosted_zone_id`, reporter les nouveaux `terraform output route53_name_servers` chez le registrar, attendre la propagation DNS |
| `data.aws_route53_zone` introuvable | Domaine sans zone hébergée ou mauvais nom | Créer la zone (`create_hosted_zone = true`) ou fournir `hosted_zone_id` |
| WAF renvoie 403 sur une requête légitime | Faux positif d'une règle managée | Consulter les logs WAF, ajouter un override ciblé si nécessaire |
| Instances `unhealthy` | Bootstrap en cours (EFS, Docker, SSM) | Attendre 5–10 min, vérifier `/var/log/user-data.log` via SSM |
| Instances `unhealthy`, `apt-get` / SSM en timeout vers Internet | NACL privée trop restrictive pour les retours NAT : l'IP source est celle du serveur distant, pas celle du NAT Gateway | Autoriser TCP `1024–65535` depuis `0.0.0.0/0` en ingress de la NACL privée (règle 140), puis remplacer les instances |
| `ssm start-session` : target not connected | Agent SSM pas encore enregistré ou IAM/NAT | Attendre 2–3 min, vérifier le rôle IAM et les NACLs |
| RDS inaccessible depuis l'application | SG/NACL ou mot de passe | Vérifier SG RDS (source SG app), NACL privée 5432, paramètre SSM `database-url` |
| `terraform destroy` bloqué sur RDS | Création/suppression Multi-AZ longue | Attendre la fin de l'opération RDS |

---

## 14. Checklist de soumission Manara

- [x] Dépôt GitHub **public** avec le code Terraform
- [x] README complet orienté Manara (ce fichier)
- [x] Diagramme d'architecture **PNG versionné** (`docs/architecture.png`) + **source éditable draw.io** (`docs/architecture.drawio`), style AWS avec icônes officielles, cartes de services et flux numérotés
- [x] WAF `AWSManagedRulesCommonRuleSet` associé à l'ALB
- [x] NACLs explicites publiques et privées
- [x] RDS PostgreSQL Multi-AZ (remplace Neon)
- [x] Route 53 + ACM + HTTPS (domaine `ajit9esser.online`, zone Route 53, ACM validé par DNS, listener HTTPS)
- [x] State distant S3 (`backend.tf`) et `.gitignore` excluant tfvars/tfstate
- [x] Secrets en SSM `SecureString`
- [x] Images ECR taguées `sha-<commit>` documentées (déployées : `sha-c9cbc1d` et `sha-c9cbc1d-migrate`)
- [x] Scripts de test (`smoke-test.ps1`, `test-failover.ps1`, `ssm-connect.ps1`)
- [x] Achat du domaine (`ajit9esser.online` chez Namecheap) + `domain_name` renseigné + `terraform apply` validé le 18/12/2026 (smoke-test OK, puis infra détruite ; redéployée le 19/12/2026 pour l'enregistrement de la vidéo)
- [x] Vidéo de 5 min enregistrée et lien ajouté dans la section 11 (`https://youtu.be/d35ZzWDBeYg`)
