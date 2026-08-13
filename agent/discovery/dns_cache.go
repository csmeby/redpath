package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverDNSCache() []telemetry.DNSEntry {
	if runtime.GOOS != "windows" {
		return []telemetry.DNSEntry{}
	}

	cmd := exec.Command("ipconfig", "/displaydns")
	output, err := cmd.Output()
	if err != nil {
		fmt.Printf("[discovery] failed to read DNS cache: %v\n", err)
		return []telemetry.DNSEntry{}
	}

	entries := []telemetry.DNSEntry{}
	seen := map[string]bool{}
	lines := strings.Split(string(output), "\n")

	var currentName string

	for _, line := range lines {
		line = strings.TrimSpace(line)

		if strings.HasPrefix(line, "Record Name") {
			parts := strings.SplitN(line, ":", 2)
			if len(parts) == 2 {
				currentName = strings.TrimSpace(parts[1])
			}
		}

		if strings.HasPrefix(line, "Record Type") || strings.HasPrefix(line, "A (Host)") {
			// Skip, we'll get the data line
		}

		if strings.HasPrefix(line, "A (Host) Record") || strings.HasPrefix(line, "AAAA Record") || strings.HasPrefix(line, "CNAME Record") {
			parts := strings.SplitN(line, ":", 2)
			if len(parts) == 2 && currentName != "" {
				data := strings.TrimSpace(parts[1])

				// Deduplicate
				key := currentName + "|" + data
				if seen[key] {
					continue
				}
				seen[key] = true

				recordType := "A"
				if strings.HasPrefix(line, "AAAA") {
					recordType = "AAAA"
				} else if strings.HasPrefix(line, "CNAME") {
					recordType = "CNAME"
				}

				// Filter out noise (localhost, microsoft telemetry, etc)
				if isNoiseDNS(currentName) {
					continue
				}

				entries = append(entries, telemetry.DNSEntry{
					Name: currentName,
					Type: recordType,
					Data: data,
				})
			}
		}
	}

	fmt.Printf("[discovery] found %d interesting DNS cache entries\n", len(entries))
	return entries
}

func isNoiseDNS(name string) bool {
	noisePatterns := []string{
		"localhost",
		"microsoft.com",
		"msftconnecttest",
		"windowsupdate",
		"bing.com",
		"msedge.net",
		"office.com",
		"office365.com",
		"live.com",
		"gstatic.com",
		"googleapis.com",
		"_dns-sd",
	}

	lower := strings.ToLower(name)
	for _, p := range noisePatterns {
		if strings.Contains(lower, p) {
			return true
		}
	}
	return false
}
