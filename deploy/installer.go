// installer/installer.go
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"

	"fyne.io/fyne/v2"
	"fyne.io/fyne/v2/app"
	"fyne.io/fyne/v2/container"
	"fyne.io/fyne/v2/dialog"
	"fyne.io/fyne/v2/widget"
	"github.com/google/uuid"
)

type Config struct {
	ServerURL    string `json:"server_url"`
	ScanInterval int    `json:"scan_interval"`
	AgentID      string `json:"agent_id"`
	APIKey       string `json:"api_key"`
}

func main() {
	// Check for admin rights
	if !isAdmin() {
		fmt.Println("Please run as administrator!")
		fmt.Println("Right-click and select 'Run as administrator'")
		fmt.Scanln()
		return
	}

	a := app.New()
	w := a.NewWindow("RedPath Agent Installer")
	w.Resize(fyne.NewSize(500, 450))
	w.CenterOnScreen()

	// Input fields
	apiKeyEntry := widget.NewEntry()
	apiKeyEntry.SetPlaceHolder("Enter API Key")
	apiKeyEntry.Text = "rp_"

	scanIntervalSelect := widget.NewSelect([]string{
		"300 seconds (5 minutes)",
		"1800 seconds (30 minutes)",
		"3600 seconds (1 hour)",
		"10800 seconds (3 hours)",
		"21600 seconds (6 hours)",
		"43200 seconds (12 hours)",
		"86400 seconds (24 hours)",
	}, func(selected string) {})
	scanIntervalSelect.SetSelectedIndex(1)

	installPathEntry := widget.NewEntry()
	installPathEntry.SetPlaceHolder("C:\\Program Files\\RedPathAgent")
	installPathEntry.Text = "C:\\Program Files\\RedPathAgent"

	statusLabel := widget.NewLabel("Ready to install")

	// Install button handler
	installButton := widget.NewButton("Install", func() {
		// Validate inputs
		if apiKeyEntry.Text == "" {
			dialog.ShowError(fmt.Errorf("API Key is required"), w)
			return
		}

		// Get values
		apiKey := apiKeyEntry.Text
		intervalStr := strings.Split(scanIntervalSelect.Selected, " ")[0]
		var interval int
		fmt.Sscanf(intervalStr, "%d", &interval)
		serverURL := serverURLEntry.Text
		installPath := installPathEntry.Text

		statusLabel.SetText("Installing...")

		// Create installation directory
		if err := os.MkdirAll(installPath, 0755); err != nil {
			dialog.ShowError(fmt.Errorf("Failed to create directory: %v", err), w)
			return
		}

		// Copy executable
		exe, _ := os.Executable()
		srcExe := filepath.Join(filepath.Dir(exe), "redpath-agent.exe")
		dstExe := filepath.Join(installPath, "redpath-agent.exe")

		if err := copyFile(srcExe, dstExe); err != nil {
			dialog.ShowError(fmt.Errorf("Failed to copy executable: %v", err), w)
			return
		}

		// Create config
		config := Config{
			ServerURL:    serverURL,
			ScanInterval: interval,
			AgentID:      uuid.New().String(),
			APIKey:       apiKey,
		}

		configData, _ := json.MarshalIndent(config, "", "  ")
		if err := os.WriteFile(filepath.Join(installPath, "config.json"), configData, 0644); err != nil {
			dialog.ShowError(fmt.Errorf("Failed to write config: %v", err), w)
			return
		}

		statusLabel.SetText("Installing Windows service...")

		// Install Windows service
		serviceName := "RedPathAgent"
		cmd := exec.Command("sc", "create", serviceName,
			"binPath=", dstExe,
			"start=", "auto",
			"DisplayName=", "RedPath Security Agent")
		cmd.Run()

		// Set recovery options
		exec.Command("sc", "failure", serviceName,
			"reset=", "86400",
			"actions=", "restart/5000/restart/10000/restart/30000").Run()

		// Start service
		statusLabel.SetText("Starting service...")
		exec.Command("net", "start", serviceName).Run()

		// Create uninstall script
		uninstallScript := fmt.Sprintf(`# uninstall.ps1
$serviceName = "RedPathAgent"
if (Get-Service -Name $serviceName -ErrorAction SilentlyContinue) {
    Stop-Service -Name $serviceName -Force
    & sc.exe delete $serviceName
}
Remove-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" -Name "RedPathAgent" -ErrorAction SilentlyContinue
Remove-Item -Path "%s" -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "RedPath Agent uninstalled successfully"
`, installPath)

		os.WriteFile(filepath.Join(installPath, "uninstall.ps1"), []byte(uninstallScript), 0644)

		statusLabel.SetText("Installation complete!")
		dialog.ShowInformation("Success", fmt.Sprintf("RedPath Agent installed successfully!\n\nService: %s\nConfig: %s\\config.json", serviceName, installPath), w)

		// Close after success
		w.Close()
	})

	// Form layout
	form := container.NewVBox(
		widget.NewLabelWithStyle("RedPath Agent Installer", fyne.TextAlignCenter, fyne.TextStyle{Bold: true}),
		widget.NewLabel("Configure your agent settings:"),
		widget.NewLabel("API Key:"),
		apiKeyEntry,
		widget.NewLabel("Scan Interval:"),
		scanIntervalSelect,
		widget.NewLabel("Installation Path:"),
		installPathEntry,
		widget.NewSeparator(),
		statusLabel,
		container.NewHBox(installButton, widget.NewButton("Cancel", func() { w.Close() })),
	)

	w.SetContent(form)
	w.ShowAndRun()
}

func isAdmin() bool {
	_, err := os.Open("\\\\.\\PHYSICALDRIVE0")
	return err == nil
}

func copyFile(src, dst string) error {
	source, err := os.Open(src)
	if err != nil {
		return err
	}
	defer source.Close()

	dest, err := os.Create(dst)
	if err != nil {
		return err
	}
	defer dest.Close()

	_, err = io.Copy(dest, source)
	return err
}