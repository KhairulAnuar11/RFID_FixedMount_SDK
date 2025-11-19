# Configure Network for SEUIC UF3-S Reader
# This script sets up your Ethernet adapter to communicate with the reader at 192.168.0.100

Write-Host "======================================"
Write-Host "Network Configuration for SEUIC Reader"
Write-Host "======================================"
Write-Host ""

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "⚠️  ERROR: This script must be run as Administrator" -ForegroundColor Red
    Write-Host ""
    Write-Host "Right-click on PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    Write-Host ""
    pause
    exit
}

# Get the Ethernet adapter
$adapter = Get-NetAdapter | Where-Object {$_.Name -like "*Ethernet*" -and $_.Status -eq "Up"} | Select-Object -First 1

if ($adapter) {
    Write-Host "Found network adapter: $($adapter.Name)" -ForegroundColor Green
    Write-Host ""
    
    # Show current configuration
    $currentIP = (Get-NetIPAddress -InterfaceIndex $adapter.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue).IPAddress
    Write-Host "Current IP Address: $currentIP"
    Write-Host ""
    
    # Ask for confirmation
    Write-Host "This will change your Ethernet adapter to:" -ForegroundColor Yellow
    Write-Host "  IP Address: 192.168.0.10"
    Write-Host "  Subnet Mask: 255.255.255.0"
    Write-Host "  Gateway: 192.168.0.1"
    Write-Host ""
    
    $confirm = Read-Host "Continue? (Y/N)"
    
    if ($confirm -eq "Y" -or $confirm -eq "y") {
        try {
            # Remove existing IP configuration
            Write-Host "Removing old IP configuration..." -ForegroundColor Cyan
            Remove-NetIPAddress -InterfaceIndex $adapter.ifIndex -AddressFamily IPv4 -Confirm:$false -ErrorAction SilentlyContinue
            Remove-NetRoute -InterfaceIndex $adapter.ifIndex -Confirm:$false -ErrorAction SilentlyContinue
            
            # Set new IP configuration
            Write-Host "Setting new IP configuration..." -ForegroundColor Cyan
            New-NetIPAddress -InterfaceIndex $adapter.ifIndex -IPAddress "192.168.0.10" -PrefixLength 24 -DefaultGateway "192.168.0.1" -ErrorAction Stop
            
            Write-Host ""
            Write-Host "✅ Network configuration updated successfully!" -ForegroundColor Green
            Write-Host ""
            Write-Host "Testing connection to reader at 192.168.0.100..." -ForegroundColor Cyan
            
            # Wait a moment for network to stabilize
            Start-Sleep -Seconds 2
            
            # Test connection
            $pingResult = Test-Connection -ComputerName "192.168.0.100" -Count 2 -Quiet
            
            if ($pingResult) {
                Write-Host "✅ Reader is reachable!" -ForegroundColor Green
                Write-Host ""
                Write-Host "You can now connect to the reader at 192.168.0.100:5084" -ForegroundColor Green
            } else {
                Write-Host "⚠️  Cannot reach reader yet. Please check:" -ForegroundColor Yellow
                Write-Host "  1. Reader is powered on"
                Write-Host "  2. Ethernet cable is properly connected"
                Write-Host "  3. Reader IP is configured as 192.168.0.100"
            }
            
        } catch {
            Write-Host "❌ Error: $($_.Exception.Message)" -ForegroundColor Red
        }
    } else {
        Write-Host "Operation cancelled." -ForegroundColor Yellow
    }
    
} else {
    Write-Host "❌ No active Ethernet adapter found!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Available adapters:" -ForegroundColor Yellow
    Get-NetAdapter | Format-Table Name, Status, LinkSpeed
}

Write-Host ""
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
