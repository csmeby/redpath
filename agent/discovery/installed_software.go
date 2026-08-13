package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverInstalledSoftware() []telemetry.SoftwareInfo {
	if runtime.GOOS != "windows" {
		return []telemetry.SoftwareInfo{}
	}

	cmd := exec.Command("wmic", "product", "get", "Name,Version", "/format:csv")
	output, err := cmd.Output()
	if err != nil {
		// wmic product can be slow/fail — try registry fallback
		return discoverSoftwareFromRegistry()
	}

	software := parseSoftwareCSV(string(output))
	if len(software) == 0 {
		software = discoverSoftwareFromRegistry()
	}

	fmt.Printf("[discovery] found %d installed software packages\n", len(software))
	return software
}

func parseSoftwareCSV(output string) []telemetry.SoftwareInfo {
	software := []telemetry.SoftwareInfo{}
	lines := strings.Split(output, "\n")

	for _, line := range lines {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "Node") {
			continue
		}

		// CSV: Node,Name,Version
		parts := strings.SplitN(line, ",", 3)
		if len(parts) < 3 {
			continue
		}

		name := strings.TrimSpace(parts[1])
		version := strings.TrimSpace(parts[2])

		if name == "" {
			continue
		}

		software = append(software, telemetry.SoftwareInfo{
			Name:    name,
			Version: version,
		})
	}
	return software
}

func discoverSoftwareFromRegistry() []telemetry.SoftwareInfo {
	software := []telemetry.SoftwareInfo{}

	regPaths := []string{
		`HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall`,
		`HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall`,
	}

	for _, regPath := range regPaths {
		cmd := exec.Command("reg", "query", regPath, "/s")
		output, err := cmd.Output()
		if err != nil {
			continue
		}

		var currentName, currentVersion string
		lines := strings.Split(string(output), "\n")

		for _, line := range lines {
			line = strings.TrimSpace(line)

			if strings.Contains(line, "DisplayName") {
				parts := strings.SplitN(line, "REG_SZ", 2)
				if len(parts) == 2 {
					currentName = strings.TrimSpace(parts[1])
				}
			}
			if strings.Contains(line, "DisplayVersion") {
				parts := strings.SplitN(line, "REG_SZ", 2)
				if len(parts) == 2 {
					currentVersion = strings.TrimSpace(parts[1])
				}
			}

			// When we hit a blank line or new key, save what we have
			if line == "" && currentName != "" {
				software = append(software, telemetry.SoftwareInfo{
					Name:    currentName,
					Version: currentVersion,
				})
				currentName = ""
				currentVersion = ""
			}
		}

		if currentName != "" {
			software = append(software, telemetry.SoftwareInfo{
				Name:    currentName,
				Version: currentVersion,
			})
		}
	}

	return software
}
