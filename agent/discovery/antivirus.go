package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverAntiVirus() []telemetry.AVProduct {
	if runtime.GOOS != "windows" {
		return []telemetry.AVProduct{}
	}

	products := []telemetry.AVProduct{}

	// Try WMI SecurityCenter2 (works on workstations)
	cmd := exec.Command("wmic", "/namespace:\\\\root\\SecurityCenter2", "path", "AntiVirusProduct", "get", "displayName,productState", "/format:csv")
	output, err := cmd.Output()
	if err == nil {
		products = append(products, parseAVOutput(string(output))...)
	}

	// Also check for common EDR processes
	edrProcesses := map[string]string{
		"MsMpEng.exe":         "Windows Defender",
		"cb.exe":              "Carbon Black",
		"CylanceSvc.exe":      "Cylance",
		"CSFalconService.exe": "CrowdStrike Falcon",
		"SentinelAgent.exe":   "SentinelOne",
		"cortex-xdr.exe":      "Cortex XDR",
		"elastic-agent.exe":   "Elastic Agent",
		"ossec-agent.exe":     "Wazuh/OSSEC",
		"taniumclient.exe":    "Tanium",
		"ntrtscan.exe":        "Trend Micro",
		"savservice.exe":      "Sophos",
		"bdagent.exe":         "Bitdefender",
		"ekrn.exe":            "ESET",
		"avp.exe":             "Kaspersky",
	}

	taskCmd := exec.Command("tasklist", "/fo", "csv", "/nh")
	taskOutput, err := taskCmd.Output()
	if err == nil {
		runningProcesses := strings.ToLower(string(taskOutput))
		for process, name := range edrProcesses {
			if strings.Contains(runningProcesses, strings.ToLower(process)) {
				// Only add if not already detected via WMI
				found := false
				for _, p := range products {
					if strings.Contains(strings.ToLower(p.Name), strings.ToLower(name)) {
						found = true
						break
					}
				}
				if !found {
					products = append(products, telemetry.AVProduct{
						Name:  name,
						State: "Running (process detected)",
					})
				}
			}
		}
	}

	if len(products) == 0 {
		fmt.Println("[discovery] WARNING: no AV/EDR products detected")
	} else {
		fmt.Printf("[discovery] found %d AV/EDR products\n", len(products))
	}

	return products
}

func parseAVOutput(output string) []telemetry.AVProduct {
	products := []telemetry.AVProduct{}
	lines := strings.Split(output, "\n")

	for _, line := range lines {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "Node") {
			continue
		}

		// CSV: Node,displayName,productState
		parts := strings.SplitN(line, ",", 3)
		if len(parts) < 3 {
			continue
		}

		name := strings.TrimSpace(parts[1])
		stateHex := strings.TrimSpace(parts[2])

		if name == "" {
			continue
		}

		state := decodeAVState(stateHex)
		products = append(products, telemetry.AVProduct{
			Name:  name,
			State: state,
		})
	}

	return products
}

func decodeAVState(stateHex string) string {
	// productState is a hex value
	// Bits 12-8 indicate scanner status
	// Bits 4 indicate definition status
	// Simplified: we report the raw value plus a human guess
	stateHex = strings.TrimSpace(stateHex)
	switch {
	case strings.Contains(stateHex, "397568"):
		return "Enabled, Up-to-date"
	case strings.Contains(stateHex, "397312"):
		return "Enabled, Out-of-date"
	case strings.Contains(stateHex, "393472"):
		return "Disabled"
	case strings.Contains(stateHex, "266240"):
		return "Enabled, Up-to-date"
	default:
		return "State: " + stateHex
	}
}
