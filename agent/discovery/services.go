package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func isUnquotedServicePath(path string) bool {
    // Skip if quoted
    if strings.HasPrefix(path, "\"") {
        return false
    }
    
    // Check if path has spaces AND points to an executable
    if !strings.Contains(path, " ") {
        return false
    }
    
    // Extract the executable path (before any arguments)
    parts := strings.Fields(path)
    if len(parts) == 0 {
        return false
    }
    
    exePath := parts[0]
    
    // Must be a .exe file
    if !strings.HasSuffix(strings.ToLower(exePath), ".exe") {
        return false
    }
    
    // Path must contain directories with spaces
    return strings.Contains(exePath, " ") && !strings.Contains(exePath, "\"")
}

func DiscoverServices() []telemetry.ServiceInfo {
	if runtime.GOOS != "windows" {
		return []telemetry.ServiceInfo{}
	}

	cmd := exec.Command("wmic", "service", "get", "Name,StartName,State,PathName", "/format:csv")
	output, err := cmd.Output()
	if err != nil {
		fmt.Printf("[discovery] failed to enumerate services: %v\n", err)
		return []telemetry.ServiceInfo{}
	}

	services := []telemetry.ServiceInfo{}
	lines := strings.Split(string(output), "\n")

	for _, line := range lines {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "Node") {
			continue
		}

		// CSV format: Node,Name,PathName,StartName,State
		parts := strings.SplitN(line, ",", 5)
		if len(parts) < 5 {
			continue
		}

		name := strings.TrimSpace(parts[1])
		path := strings.TrimSpace(parts[2])
		account := strings.TrimSpace(parts[3])
		state := strings.TrimSpace(parts[4])

		if name == "" {
			continue
		}

		svc := telemetry.ServiceInfo{
			Name:    name,
			Account: account,
			State:   state,
			Path:    path,
		}

		// Check for unquoted service path (privesc vector)
		if isUnquotedServicePath(path) {
			svc.UnquotedPath = true
		}

		services = append(services, svc)
	}

	// Count interesting findings
	unquoted := 0
	domainAccounts := 0
	for _, s := range services {
		if s.UnquotedPath {
			unquoted++
		}
		if strings.Contains(s.Account, "\\") && !strings.EqualFold(s.Account, "LocalSystem") {
			domainAccounts++
		}
	}

	fmt.Printf("[discovery] found %d services (%d unquoted paths, %d domain accounts)\n", len(services), unquoted, domainAccounts)
	return services
}
