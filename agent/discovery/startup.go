package discovery

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverStartupItems() []telemetry.StartupItem {
	if runtime.GOOS != "windows" {
		return []telemetry.StartupItem{}
	}

	items := []telemetry.StartupItem{}

	// Check registry Run keys
	runKeys := []struct {
		Path     string
		Location string
	}{
		{`HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`, "HKLM Run"},
		{`HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`, "HKCU Run"},
		{`HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce`, "HKLM RunOnce"},
		{`HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce`, "HKCU RunOnce"},
	}

	for _, rk := range runKeys {
		cmd := exec.Command("reg", "query", rk.Path)
		output, err := cmd.Output()
		if err != nil {
			continue
		}

		lines := strings.Split(string(output), "\n")
		for _, line := range lines {
			line = strings.TrimSpace(line)
			if line == "" || strings.HasPrefix(line, "HKEY") {
				continue
			}

			// Format: Name    REG_SZ    Value
			parts := strings.SplitN(line, "REG_SZ", 2)
			if len(parts) < 2 {
				parts = strings.SplitN(line, "REG_EXPAND_SZ", 2)
			}
			if len(parts) < 2 {
				continue
			}

			name := strings.TrimSpace(parts[0])
			command := strings.TrimSpace(parts[1])

			items = append(items, telemetry.StartupItem{
				Name:     name,
				Command:  command,
				Location: rk.Location,
			})
		}
	}

	// Check Startup folders
	startupPaths := []struct {
		Path     string
		Location string
	}{
		{filepath.Join(os.Getenv("APPDATA"), "Microsoft", "Windows", "Start Menu", "Programs", "Startup"), "User Startup Folder"},
		{filepath.Join(os.Getenv("PROGRAMDATA"), "Microsoft", "Windows", "Start Menu", "Programs", "Startup"), "All Users Startup Folder"},
	}

	for _, sp := range startupPaths {
		entries, err := os.ReadDir(sp.Path)
		if err != nil {
			continue
		}

		for _, entry := range entries {
			if entry.IsDir() || entry.Name() == "desktop.ini" {
				continue
			}

			items = append(items, telemetry.StartupItem{
				Name:     entry.Name(),
				Command:  filepath.Join(sp.Path, entry.Name()),
				Location: sp.Location,
			})
		}
	}

	fmt.Printf("[discovery] found %d startup/persistence items\n", len(items))
	return items
}
