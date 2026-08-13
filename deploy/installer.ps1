# installer.ps1
# RedPath Agent GUI Installer

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

# Run as admin check
if (-NOT ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    [System.Windows.Forms.MessageBox]::Show("Please run as administrator!", "RedPath Installer", "OK", "Error")
    exit 1
}

# Create form
$form = New-Object System.Windows.Forms.Form
$form.Text = "RedPath Agent Installer"
$form.Size = New-Object System.Drawing.Size(500, 450)
$form.StartPosition = "CenterScreen"
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false
$form.BackColor = "#f0f0f0"

# Title
$title = New-Object System.Windows.Forms.Label
$title.Text = "RedPath Agent Installation"
$title.Font = New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Bold)
$title.Location = New-Object System.Drawing.Point(20, 20)
$title.Size = New-Object System.Drawing.Size(460, 35)
$form.Controls.Add($title)

# Subtitle
$subtitle = New-Object System.Windows.Forms.Label
$subtitle.Text = "Configure your agent settings"
$subtitle.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$subtitle.ForeColor = "#666666"
$subtitle.Location = New-Object System.Drawing.Point(20, 55)
$subtitle.Size = New-Object System.Drawing.Size(460, 25)
$form.Controls.Add($subtitle)

# API Key Label
$apiLabel = New-Object System.Windows.Forms.Label
$apiLabel.Text = "API Key:"
$apiLabel.Font = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)
$apiLabel.Location = New-Object System.Drawing.Point(20, 100)
$apiLabel.Size = New-Object System.Drawing.Size(100, 25)
$form.Controls.Add($apiLabel)

# API Key Input
$apiInput = New-Object System.Windows.Forms.TextBox
$apiInput.Location = New-Object System.Drawing.Point(120, 98)
$apiInput.Size = New-Object System.Drawing.Size(340, 25)
$apiInput.Font = New-Object System.Drawing.Font("Consolas", 10)
$apiInput.Text = "rp_"
$form.Controls.Add($apiInput)

# Scan Interval Label
$intervalLabel = New-Object System.Windows.Forms.Label
$intervalLabel.Text = "Scan Interval:"
$intervalLabel.Font = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)
$intervalLabel.Location = New-Object System.Drawing.Point(20, 140)
$intervalLabel.Size = New-Object System.Drawing.Size(100, 25)
$form.Controls.Add($intervalLabel)

# Scan Interval Combo
$intervalCombo = New-Object System.Windows.Forms.ComboBox
$intervalCombo.Location = New-Object System.Drawing.Point(120, 138)
$intervalCombo.Size = New-Object System.Drawing.Size(340, 25)
$intervalCombo.DropDownStyle = "DropDownList"
$intervalCombo.Items.AddRange(@("300 seconds (5 minutes)", "1800 seconds (30 minutes)", "3600 seconds (1 hour)", "10800 seconds (3 hours)", "21600 seconds (6 hours)", "43200 seconds (12 hours)", "86400 seconds (24 hours)"))
$intervalCombo.SelectedIndex = 1
$form.Controls.Add($intervalCombo)

# Installation Path Label
$pathLabel = New-Object System.Windows.Forms.Label
$pathLabel.Text = "Installation Path:"
$pathLabel.Font = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)
$pathLabel.Location = New-Object System.Drawing.Point(20, 220)
$pathLabel.Size = New-Object System.Drawing.Size(120, 25)
$form.Controls.Add($pathLabel)

# Installation Path Input
$pathInput = New-Object System.Windows.Forms.TextBox
$pathInput.Location = New-Object System.Drawing.Point(140, 218)
$pathInput.Size = New-Object System.Drawing.Size(260, 25)
$pathInput.Text = "$env:ProgramFiles\RedPathAgent"
$form.Controls.Add($pathInput)

# Browse Button
$browseButton = New-Object System.Windows.Forms.Button
$browseButton.Text = "Browse..."
$browseButton.Location = New-Object System.Drawing.Point(405, 217)
$browseButton.Size = New-Object System.Drawing.Size(75, 25)
$browseButton.Add_Click({
    $folderBrowser = New-Object System.Windows.Forms.FolderBrowserDialog
    $folderBrowser.Description = "Select installation folder"
    $folderBrowser.ShowDialog()
    $pathInput.Text = $folderBrowser.SelectedPath
})
$form.Controls.Add($browseButton)

# Progress Bar (hidden initially)
$progressBar = New-Object System.Windows.Forms.ProgressBar
$progressBar.Location = New-Object System.Drawing.Point(20, 300)
$progressBar.Size = New-Object System.Drawing.Size(460, 25)
$progressBar.Visible = $false
$form.Controls.Add($progressBar)

# Status Label
$statusLabel = New-Object System.Windows.Forms.Label
$statusLabel.Location = New-Object System.Drawing.Point(20, 335)
$statusLabel.Size = New-Object System.Drawing.Size(460, 30)
$statusLabel.Text = ""
$statusLabel.ForeColor = "#0066cc"
$form.Controls.Add($statusLabel)

# Install Button
$installButton = New-Object System.Windows.Forms.Button
$installButton.Text = "Install"
$installButton.Location = New-Object System.Drawing.Point(280, 370)
$installButton.Size = New-Object System.Drawing.Size(100, 30)
$installButton.BackColor = "#4CAF50"
$installButton.ForeColor = "White"
$installButton.FlatStyle = "Flat"
$installButton.Add_Click({
    # Validate API Key
    if ([string]::IsNullOrWhiteSpace($apiInput.Text)) {
        [System.Windows.Forms.MessageBox]::Show("API Key is required!", "Validation Error", "OK", "Error")
        return
    }
    
    # Disable controls during installation
    $installButton.Enabled = $false
    $browseButton.Enabled = $false
    $progressBar.Visible = $true
    $statusLabel.Text = "Installing RedPath Agent..."
    $statusLabel.ForeColor = "#0066cc"
    $progressBar.Value = 10
    
    # Get values
    $apiKey = $apiInput.Text
    $interval = $intervalCombo.SelectedItem -replace '[^0-9]', ''
    $installPath = $pathInput.Text
    
    try {
        # Create installation directory
        if (!(Test-Path $installPath)) {
            New-Item -ItemType Directory -Path $installPath -Force | Out-Null
        }
        
        $progressBar.Value = 20
        $statusLabel.Text = "Copying files..."
        
        # Copy agent executable
        if (Test-Path ".\redpath-agent.exe") {
            Copy-Item ".\redpath-agent.exe" "$installPath\" -Force
        } else {
            throw "redpath-agent.exe not found in current directory"
        }
        
        $progressBar.Value = 40
        $statusLabel.Text = "Generating configuration..."
        
        # Generate config.json
        $config = @{
            server_url = "http://localhost:8000"
            scan_interval = [int]$interval
            agent_id = [guid]::NewGuid().ToString()
            api_key = $apiKey
        }
        
        $config | ConvertTo-Json | Set-Content "$installPath\config.json"
        
        $progressBar.Value = 60
        $statusLabel.Text = "Installing Windows service..."
        
        # Install Windows service
        $serviceName = "RedPathAgent"
        $serviceExists = Get-Service -Name $serviceName -ErrorAction SilentlyContinue
        
        if ($serviceExists) {
            Stop-Service -Name $serviceName -Force -ErrorAction SilentlyContinue
            & sc.exe delete $serviceName
            Start-Sleep -Seconds 2
        }
        
        # Create service
        & sc.exe create $serviceName binPath= "$installPath\redpath-agent.exe" start= auto DisplayName= "RedPath Security Agent"
        
        if ($LASTEXITCODE -eq 0) {
            $statusLabel.Text = "Service created successfully"
        } else {
            # Fallback to startup registry
            Set-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" -Name "RedPathAgent" -Value "$installPath\redpath-agent.exe"
            $statusLabel.Text = "Added to startup (service creation failed)"
        }
        
        $progressBar.Value = 80
        $statusLabel.Text = "Starting service..."
        
        # Set recovery options
        & sc.exe failure $serviceName reset= 86400 actions= restart/5000/restart/10000/restart/30000
        
        # Start the service
        Start-Service -Name $serviceName -ErrorAction SilentlyContinue
        
        $progressBar.Value = 100
        $statusLabel.Text = "Installation complete!"
        $statusLabel.ForeColor = "#4CAF50"
        
        # Create uninstall script
        $uninstallScript = @'
# uninstall.ps1
$serviceName = "RedPathAgent"
if (Get-Service -Name $serviceName -ErrorAction SilentlyContinue) {
    Stop-Service -Name $serviceName -Force
    & sc.exe delete $serviceName
}
Remove-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" -Name "RedPathAgent" -ErrorAction SilentlyContinue
Remove-Item -Path "{0}" -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "RedPath Agent uninstalled successfully"
'@ -f $installPath
        
        Set-Content "$installPath\uninstall.ps1" $uninstallScript
        
        [System.Windows.Forms.MessageBox]::Show("RedPath Agent installed successfully!`n`nService: $serviceName`nConfig: $installPath\config.json", "Installation Complete", "OK", "Information")
        
        # Close the installer
        $form.Close()
        
    } catch {
        $statusLabel.Text = "Installation failed: $($_.Exception.Message)"
        $statusLabel.ForeColor = "#ff0000"
        [System.Windows.Forms.MessageBox]::Show("Installation failed: $($_.Exception.Message)", "Error", "OK", "Error")
        $installButton.Enabled = $true
        $browseButton.Enabled = $true
        $progressBar.Visible = $false
    }
})
$form.Controls.Add($installButton)

# Cancel Button
$cancelButton = New-Object System.Windows.Forms.Button
$cancelButton.Text = "Cancel"
$cancelButton.Location = New-Object System.Drawing.Point(390, 370)
$cancelButton.Size = New-Object System.Drawing.Size(90, 30)
$cancelButton.Add_Click({ $form.Close() })
$form.Controls.Add($cancelButton)

# Show the form
$form.ShowDialog()