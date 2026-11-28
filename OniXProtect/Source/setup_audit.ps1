# OniXProtect - WatCher: SACL Setup (auditoria do Sistema de ficheiros)
# Auto-eleva para Admin se necessario

# --- Auto-elevacao ---
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "[*] A solicitar permissoes de Administrador..." -ForegroundColor Yellow
    Start-Process PowerShell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    exit
}

$ErrorActionPreference = "Stop"
Write-Host "[*] OniXProtect - Setup do WatCher (Admin)" -ForegroundColor Cyan
Write-Host ""

# --- 1. Ativar File System auditing (PT-PT: "Sistema de ficheiros") ---
Write-Host "[1/3] A activar auditing do Sistema de ficheiros..." -ForegroundColor Yellow
auditpol /set /subcategory:"Sistema de ficheiros" /success:enable /failure:enable
if ($LASTEXITCODE -ne 0) {
    Write-Host "[!] Erro ao activar auditing." -ForegroundColor Red
    pause
    exit 1
}
Write-Host "       OK" -ForegroundColor Green

# --- 2. Pastas a proteger ---
$discordPaths = @(
    "$env:APPDATA\discord\Local State",
    "$env:APPDATA\discord\Local Storage",
    "$env:APPDATA\discord\Session Storage",
    "$env:APPDATA\discord\WebStorage",
    "$env:APPDATA\discordptb\Local State",
    "$env:APPDATA\discordptb\Local Storage",
    "$env:APPDATA\discordptb\Session Storage",
    "$env:APPDATA\discordcanary\Local State",
    "$env:APPDATA\discordcanary\Local Storage",
    "$env:APPDATA\discordcanary\Session Storage"
)

Write-Host "[2/3] A aplicar SACLs..." -ForegroundColor Yellow
$protected = 0
foreach ($path in $discordPaths) {
    if (Test-Path $path) {
        try {
            $acl = Get-Acl -Path $path -Audit
            $rule = New-Object System.Security.AccessControl.FileSystemAuditRule(
                "Everyone",
                "ReadData,ReadAttributes,ReadExtendedAttributes",
                "ContainerInherit,ObjectInherit",
                "None",
                "Success,Failure"
            )
            $acl.AddAuditRule($rule)
            Set-Acl -Path $path -AclObject $acl
            Write-Host "       [OK] $path" -ForegroundColor Green
            $protected++
        } catch {
            Write-Host "       [ERRO] $path : $($_.Exception.Message)" -ForegroundColor Red
        }
    } else {
        Write-Host "       [--] $path (nao existe)" -ForegroundColor DarkGray
    }
}
Write-Host "       $protected pastas protegidas" -ForegroundColor Cyan

# --- 3. Conceder acesso ao Security Event Log para o user atual ---
Write-Host "[3/3] A conceder acesso ao Security Event Log..." -ForegroundColor Yellow
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
try {
    # Adicionar o user ao grupo "Event Log Readers" OU dar acesso direto
    net localgroup "Leitores de Registos de Eventos" "$env:USERDOMAIN\$env:USERNAME" /add 2>$null
    Write-Host "       OK - user adicionado aos Leitores de Registos de Eventos" -ForegroundColor Green
} catch {
    Write-Host "       Aviso: nao foi possivel adicionar ao grupo. O watcher pode precisar de Admin." -ForegroundColor Yellow
}

# --- Verificar ---
Write-Host ""
$auditStatus = auditpol /get /subcategory:"Sistema de ficheiros" 2>$null | Select-String "Sistema de ficheiros"
Write-Host "  $auditStatus" -ForegroundColor White

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "[OK] Setup completo!" -ForegroundColor Green
Write-Host "    Abre o OniXProtect e liga o WatCher no card WatCher" -ForegroundColor White
Write-Host "    (ou corre: Bin\OniXProtect\Data\Plugins\watcher\watcher.exe)" -ForegroundColor DarkGray
Write-Host "========================================" -ForegroundColor Cyan
pause
