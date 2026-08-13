package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverFirewall() ([]telemetry.FirewallProfile, []telemetry.FirewallRule) {
	if runtime.GOOS != "windows" {
		return []telemetry.FirewallProfile{}, []telemetry.FirewallRule{}
	}

	profiles := discoverFirewallProfiles()
	rules := discoverFirewallRules()

	return profiles, rules
}

func discoverFirewallProfiles() []telemetry.FirewallProfile {
	profiles := []telemetry.FirewallProfile{}

	profileNames := []string{"domainprofile", "privateprofile", "publicprofile"}
	friendlyNames := []string{"Domain", "Private", "Public"}

	for i, profile := range profileNames {
		cmd := exec.Command("netsh", "advfirewall", "show", profile)
		output, err := cmd.Output()
		if err != nil {
			continue
		}

		enabled := true
		lines := strings.Split(string(output), "\n")
		for _, line := range lines {
			line = strings.TrimSpace(line)
			if strings.HasPrefix(line, "State") {
				if strings.Contains(strings.ToLower(line), "off") {
					enabled = false
				}
			}
		}

		profiles = append(profiles, telemetry.FirewallProfile{
			Profile: friendlyNames[i],
			Enabled: enabled,
		})
	}

	disabled := 0
	for _, p := range profiles {
		if !p.Enabled {
			disabled++
		}
	}
	fmt.Printf("[discovery] firewall profiles: %d total, %d disabled\n", len(profiles), disabled)
	return profiles
}

func discoverFirewallRules() []telemetry.FirewallRule {
	rules := []telemetry.FirewallRule{}

	// Get inbound allow rules (most interesting for attack surface)
	cmd := exec.Command("netsh", "advfirewall", "firewall", "show", "rule", "name=all", "dir=in")
	output, err := cmd.Output()
	if err != nil {
		fmt.Printf("[discovery] failed to enumerate firewall rules: %v\n", err)
		return rules
	}

	lines := strings.Split(string(output), "\n")
	var current telemetry.FirewallRule
	inRule := false

	for _, line := range lines {
		line = strings.TrimSpace(line)

		if strings.HasPrefix(line, "Rule Name:") {
			if inRule && current.Name != "" && strings.EqualFold(current.Action, "Allow") {
				rules = append(rules, current)
			}
			current = telemetry.FirewallRule{Direction: "In"}
			current.Name = strings.TrimSpace(strings.TrimPrefix(line, "Rule Name:"))
			inRule = true
		} else if strings.HasPrefix(line, "Enabled:") {
			val := strings.TrimSpace(strings.TrimPrefix(line, "Enabled:"))
			current.Enabled = strings.EqualFold(val, "Yes")
		} else if strings.HasPrefix(line, "Action:") {
			current.Action = strings.TrimSpace(strings.TrimPrefix(line, "Action:"))
		} else if strings.HasPrefix(line, "LocalPort:") {
			current.Port = strings.TrimSpace(strings.TrimPrefix(line, "LocalPort:"))
		}
	}

	// Don't forget the last rule
	if inRule && current.Name != "" && strings.EqualFold(current.Action, "Allow") {
		rules = append(rules, current)
	}

	// Filter to only enabled Allow rules with specific ports
	filtered := []telemetry.FirewallRule{}
	for _, r := range rules {
		if r.Enabled && r.Port != "" && r.Port != "Any" {
			filtered = append(filtered, r)
		}
	}

	fmt.Printf("[discovery] found %d enabled inbound allow rules with specific ports\n", len(filtered))
	return filtered
}
