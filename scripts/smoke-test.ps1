<#
.SYNOPSIS
    Verifie les points cles du projet SAA-C03 apres un terraform apply.

.DESCRIPTION
    Controle sans rien modifier :
      - l'URL publique (ALB ou domaine HTTPS) et la redirection HTTP -> HTTPS ;
      - le blocage WAF d'une requete malveillante (SQLi / XSS) ;
      - RDS PostgreSQL en Multi-AZ ;
      - les associations NACL publique/privee ;
      - les parametres SSM de type SecureString ;
      - l'Auto Scaling Group et ses instances reparties sur 2 AZ.

.PARAMETER Region
    Region AWS. Defaut : us-east-1.

.EXAMPLE
    .\scripts\smoke-test.ps1

.EXAMPLE
    .\scripts\smoke-test.ps1 -SkipWaf
#>
[CmdletBinding()]
param(
    [string]$Region = "us-east-1",
    [switch]$SkipWaf
)

$ErrorActionPreference = "Stop"

function Invoke-AwsJson {
    param([string[]]$AwsArgs)
    $raw = & aws @AwsArgs --region $Region --output json 2>&1
    if ($LASTEXITCODE -ne 0) { throw (($raw | Out-String).Trim()) }
    return (($raw | Out-String) | ConvertFrom-Json)
}

function Get-TerraformOutput {
    param([string]$Name)
    Push-Location (Join-Path $PSScriptRoot "..\terraform")
    try {
        return (terraform output -raw $Name 2>$null)
    }
    finally {
        Pop-Location
    }
}

function Write-Check {
    param([string]$Label, [bool]$Ok, [string]$Detail = "")
    if ($Ok) {
        Write-Host "[OK]   $Label $Detail" -ForegroundColor Green
    }
    else {
        Write-Host "[FAIL] $Label $Detail" -ForegroundColor Red
        $script:failures++
    }
}

$script:failures = 0

Write-Host "=== Smoke test SAA-C03 ===" -ForegroundColor Cyan
$identity = Invoke-AwsJson @("sts", "get-caller-identity")
Write-Host "Compte AWS : $($identity.Account) / $($identity.Arn)"

# -----------------------------------------------------------------------------
# 1. URL publique / HTTPS
# -----------------------------------------------------------------------------
$appUrl = Get-TerraformOutput "app_url"
$domain = Get-TerraformOutput "domain_name"
Write-Host "`n--- Application ---"
Write-Host "URL : $appUrl"

$status = & curl.exe -s -o NUL -L --max-time 20 -w "%{http_code}" $appUrl
Write-Check "Application joignable (HTTP 200)" ($status -eq "200") "(code $status)"

if ($domain) {
    $httpCode = & curl.exe -s -o NUL --max-time 20 -w "%{http_code}" "http://$domain"
    Write-Check "Redirection HTTP -> HTTPS (301)" ($httpCode -eq "301") "(code $httpCode)"

    $httpsCode = & curl.exe -s -o NUL --max-time 20 -w "%{http_code}" "https://$domain"
    Write-Check "HTTPS valide sur $domain" ($httpsCode -eq "200") "(code $httpsCode)"
}

# -----------------------------------------------------------------------------
# 2. WAF : requete SQLi doit etre bloquee (403)
# -----------------------------------------------------------------------------
Write-Host "`n--- WAF ---"
if ($SkipWaf) {
    Write-Host "[SKIP] Test WAF ignore (-SkipWaf)"
}
else {
    $sqliUrl = "$($appUrl.TrimEnd('/'))/?id=1%27%20OR%20%271%27%3D%271"
    $wafCode = & curl.exe -s -o NUL --max-time 20 -w "%{http_code}" -A "smoke-test" $sqliUrl
    Write-Check "Requete SQLi bloquee par WAF (403)" ($wafCode -eq "403") "(code $wafCode)"
}

# -----------------------------------------------------------------------------
# 3. RDS PostgreSQL Multi-AZ
# -----------------------------------------------------------------------------
Write-Host "`n--- RDS PostgreSQL ---"
$rdsId = Get-TerraformOutput "rds_instance_identifier"
$db = (Invoke-AwsJson @("rds", "describe-db-instances", "--db-instance-identifier", $rdsId)).DBInstances[0]
Write-Check "RDS Multi-AZ actif" ($db.MultiAZ -eq $true) "(MultiAZ=$($db.MultiAZ))"
Write-Check "RDS non accessible publiquement" ($db.PubliclyAccessible -eq $false)
Write-Check "RDS chiffre au repos" ($db.StorageEncrypted -eq $true)
Write-Host "       Engine   : $($db.Engine) $($db.EngineVersion)"
Write-Host "       Endpoint : $($db.Endpoint.Address):$($db.Endpoint.Port)"
Write-Host "       AZ       : $($db.AvailabilityZone)"

# -----------------------------------------------------------------------------
# 4. NACL publiques / privees
# -----------------------------------------------------------------------------
Write-Host "`n--- NACLs ---"
$vpcId = Get-TerraformOutput "vpc_id"
$nacls = (Invoke-AwsJson @("ec2", "describe-network-acls", "--filters", "Name=vpc-id,Values=$vpcId")).NetworkAcls
foreach ($nacl in $nacls) {
    if ($nacl.IsDefault) { continue }
    $name = ($nacl.Tags | Where-Object { $_.Key -eq "Name" }).Value
    Write-Host "       $name : $($nacl.Associations.Count) association(s), $($nacl.Entries.Count) regles"
    Write-Check "NACL $name associee" ($nacl.Associations.Count -ge 2)
}

# -----------------------------------------------------------------------------
# 5. SSM Parameter Store SecureString
# -----------------------------------------------------------------------------
Write-Host "`n--- SSM Parameter Store ---"
$prefix = Get-TerraformOutput "ssm_parameter_prefix"
$params = (Invoke-AwsJson @(
    "ssm", "describe-parameters",
    "--parameter-filters", "Key=Name,Option=BeginsWith,Values=$prefix/"
)).Parameters
foreach ($p in $params) {
    Write-Host "       $($p.Name) [$($p.Type)]"
}
Write-Check "Parametres SSM presents" ($params.Count -ge 3)
Write-Check "Tous les parametres sont SecureString" (($params | Where-Object { $_.Type -ne "SecureString" }).Count -eq 0)

# -----------------------------------------------------------------------------
# 6. Auto Scaling Group et repartition Multi-AZ
# -----------------------------------------------------------------------------
Write-Host "`n--- Auto Scaling Group ---"
$asgName = Get-TerraformOutput "autoscaling_group_name"
$asg = (Invoke-AwsJson @("autoscaling", "describe-auto-scaling-groups", "--auto-scaling-group-names", $asgName)).AutoScalingGroups[0]
$inService = @($asg.Instances | Where-Object { $_.LifecycleState -eq "InService" })
$azs = @($inService | ForEach-Object { $_.AvailabilityZone } | Sort-Object -Unique)
Write-Host "       ASG      : $asgName"
Write-Host "       Instances: $($inService.Count) InService"
Write-Host "       AZs      : $($azs -join ', ')"
Write-Check "ASG avec au moins 2 instances InService" ($inService.Count -ge 2)
Write-Check "Instances reparties sur 2 AZ" ($azs.Count -ge 2)

# -----------------------------------------------------------------------------
# Resume
# -----------------------------------------------------------------------------
Write-Host ""
if ($script:failures -eq 0) {
    Write-Host "=== Tous les controles sont OK ===" -ForegroundColor Green
    exit 0
}
else {
    Write-Host "=== $($script:failures) controle(s) en echec ===" -ForegroundColor Red
    exit 1
}
