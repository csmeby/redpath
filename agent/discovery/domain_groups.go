package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"
)

var domainGroupsToCheck = []string{
	"Domain Admins",
	"Enterprise Admins",
	"Schema Admins",
	"Account Operators",
	"Server Operators",
	"Backup Operators",
}

func DiscoverDomainGroups() map[string][]string {
	if runtime.GOOS != "windows" {
		return map[string][]string{}
	}

	groups := map[string][]string{}

	for _, groupName := range domainGroupsToCheck {
		cmd := exec.Command("net", "group", groupName, "/domain")
		output, err := cmd.Output()
		if err != nil {
			// Likely not domain-joined or group doesn't exist
			continue
		}

		members := parseDomainGroupOutput(string(output))
		if len(members) > 0 {
			groups[groupName] = members
		}
	}

	total := 0
	for _, members := range groups {
		total += len(members)
	}
	fmt.Printf("[discovery] found %d members across %d domain groups\n", total, len(groups))
	return groups
}

func parseDomainGroupOutput(output string) []string {
	lines := strings.Split(output, "\n")
	members := []string{}
	startParsing := false

	for _, line := range lines {
		line = strings.TrimSpace(line)

		if strings.HasPrefix(line, "---") {
			startParsing = true
			continue
		}

		if !startParsing || line == "" {
			continue
		}

		if strings.Contains(line, "The command completed successfully") {
			break
		}

		// Members can be listed multiple per line separated by spaces
		parts := strings.Fields(line)
		for _, p := range parts {
			p = strings.TrimSpace(p)
			if p != "" {
				members = append(members, p)
			}
		}
	}

	return members
}
