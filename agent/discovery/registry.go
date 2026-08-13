package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

type registryCheck struct {
	Key      string
	Value    string
	Severity string
	Desc     string
}

var securityChecks = []registryCheck{
	{
		Key:      `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon`,
		Value:    "DefaultPassword",
		Severity: "critical",
		Desc:     "Auto-logon password stored in registry",
	},
	{
		Key:      `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon`,
		Value:    "DefaultUserName",
		Severity: "high",
		Desc:     "Auto-logon username configured",
	},
	{
		Key:      `HKLM\SYSTEM\CurrentControlSet\Control\SecurityProviders\WDigest`,
		Value:    "UseLogonCredential",
		Severity: "critical",
		Desc:     "WDigest plaintext credential caching",
	},
	{
		Key:      `HKLM\SYSTEM\CurrentControlSet\Control\Lsa`,
		Value:    "RunAsPPL",
		Severity: "high",
		Desc:     "LSA Protection status",
	},
	{
		Key:      `HKLM\SOFTWARE\Policies\Microsoft\Windows\Installer`,
		Value:    "AlwaysInstallElevated",
		Severity: "critical",
		Desc:     "AlwaysInstallElevated - MSI privesc vector",
	},
	{
		Key:      `HKCU\SOFTWARE\Policies\Microsoft\Windows\Installer`,
		Value:    "AlwaysInstallElevated",
		Severity: "critical",
		Desc:     "AlwaysInstallElevated (user) - MSI privesc vector",
	},
	{
		Key:      `HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server`,
		Value:    "fDenyTSConnections",
		Severity: "medium",
		Desc:     "RDP enabled/disabled status",
	},
	{
		Key:      `HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp`,
		Value:    "UserAuthentication",
		Severity: "high",
		Desc:     "Network Level Authentication for RDP",
	},
	{
		Key:      `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System`,
		Value:    "EnableLUA",
		Severity: "high",
		Desc:     "UAC status",
	},
	{
		Key:      `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System`,
		Value:    "ConsentPromptBehaviorAdmin",
		Severity: "medium",
		Desc:     "UAC consent prompt behavior",
	},
}

func CheckRegistry() []telemetry.RegistryFinding {
	if runtime.GOOS != "windows" {
		return []telemetry.RegistryFinding{}
	}

	findings := []telemetry.RegistryFinding{}

	for _, check := range securityChecks {
		cmd := exec.Command("reg", "query", check.Key, "/v", check.Value)
		output, err := cmd.Output()
		if err != nil {
			// Key or value doesn't exist — that's info too for some checks
			continue
		}

		data := parseRegOutput(string(output), check.Value)
		if data == "" {
			continue
		}

		finding := telemetry.RegistryFinding{
			Key:      check.Key + "\\" + check.Value,
			Value:    check.Value,
			Data:     data,
			Severity: check.Severity,
		}

		// WDigest: if UseLogonCredential is 1, that's critical
		if check.Value == "UseLogonCredential" && data == "0x1" {
			finding.Severity = "critical"
		}

		// AlwaysInstallElevated: only critical if value is 1
		if check.Value == "AlwaysInstallElevated" && data != "0x1" {
			continue // Not exploitable
		}

		// LSA protection: RunAsPPL = 1 is GOOD, 0 or missing is bad
		if check.Value == "RunAsPPL" && data == "0x1" {
			finding.Severity = "low" // Protected, not a finding
		}

		findings = append(findings, finding)
	}

	fmt.Printf("[discovery] found %d registry security findings\n", len(findings))
	return findings
}

func parseRegOutput(output string, valueName string) string {
	lines := strings.Split(output, "\n")
	for _, line := range lines {
		line = strings.TrimSpace(line)
		if strings.Contains(line, valueName) {
			parts := strings.Fields(line)
			if len(parts) >= 3 {
				return parts[len(parts)-1]
			}
		}
	}
	return ""
}
