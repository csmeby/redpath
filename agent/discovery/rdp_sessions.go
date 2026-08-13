package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverRDPSessions() []telemetry.RDPSession {
	if runtime.GOOS != "windows" {
		return []telemetry.RDPSession{}
	}

	// Try multiple methods in order of preference
	sessions := queryUserForRDPSessions()
	if len(sessions) > 0 {
		fmt.Printf("[discovery] found %d RDP sessions via query user\n", len(sessions))
		return sessions
	}

	sessions = qwinstaForRDPSessions()
	if len(sessions) > 0 {
		fmt.Printf("[discovery] found %d RDP sessions via qwinsta\n", len(sessions))
		return sessions
	}

	sessions = netstatForRDPSessions()
	if len(sessions) > 0 {
		fmt.Printf("[discovery] found %d RDP sessions via netstat\n", len(sessions))
		return sessions
	}

	sessions = wmiForRDPSessions()
	if len(sessions) > 0 {
		fmt.Printf("[discovery] found %d RDP sessions via WMI\n", len(sessions))
		return sessions
	}

	fmt.Println("[discovery] no RDP sessions found via any method")
	return []telemetry.RDPSession{}
}

func queryUserForRDPSessions() []telemetry.RDPSession {
	cmd := exec.Command("query", "user")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	sessions := []telemetry.RDPSession{}
	lines := strings.Split(string(output), "\n")

	for i, line := range lines {
		if i == 0 || strings.TrimSpace(line) == "" {
			continue
		}

		fields := strings.Fields(line)
		if len(fields) < 4 {
			continue
		}

		username := strings.TrimPrefix(fields[0], ">")
		sessionID := ""
		state := ""

		// Check if this is an RDP session
		isRDP := false
		for _, field := range fields {
			if strings.Contains(strings.ToLower(field), "rdp") {
				isRDP = true
				break
			}
		}

		// Parse based on format
		if len(fields) >= 4 {
			if strings.Contains(fields[1], "rdp") {
				// Format: username sessionname id state
				sessionID = fields[2]
				state = fields[3]
			} else {
				// Format: username id state something
				sessionID = fields[1]
				state = fields[2]
			}
		}

		if isRDP && username != "" && username != "USERNAME" {
			sessions = append(sessions, telemetry.RDPSession{
				User:  username,
				ID:    sessionID,
				State: state,
			})
		}
	}

	return sessions
}

func qwinstaForRDPSessions() []telemetry.RDPSession {
	cmd := exec.Command("qwinsta")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	sessions := []telemetry.RDPSession{}
	lines := strings.Split(string(output), "\n")

	for i, line := range lines {
		if i == 0 || strings.TrimSpace(line) == "" {
			continue
		}

		fields := strings.Fields(line)
		if len(fields) < 4 {
			continue
		}

		sessionName := strings.TrimPrefix(fields[0], ">")
		username := fields[1]
		id := fields[2]
		state := fields[3]

		// Skip services/console with no users and listening sessions
		if username == "" || username == "services" || username == "console" || state == "Listen" {
			continue
		}

		// Check if it's an RDP session (session name often contains "rdp" or "RDP")
		if strings.Contains(strings.ToLower(sessionName), "rdp") || username != "" {
			sessions = append(sessions, telemetry.RDPSession{
				User:  username,
				ID:    id,
				State: state,
			})
		}
	}

	return sessions
}

func netstatForRDPSessions() []telemetry.RDPSession {
	cmd := exec.Command("netstat", "-n")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	lines := strings.Split(string(output), "\n")
	sessions := []telemetry.RDPSession{}
	count := 0

	for _, line := range lines {
		// Look for established connections on port 3389 (RDP)
		if strings.Contains(line, ":3389") && strings.Contains(line, "ESTABLISHED") {
			fields := strings.Fields(line)
			if len(fields) >= 3 {
				remoteAddr := fields[2]
				// Extract IP, ignore localhost
				if !strings.Contains(remoteAddr, "127.0.0.1") && !strings.Contains(remoteAddr, "0.0.0.0") {
					count++
					// Split IP and port
					addrParts := strings.Split(remoteAddr, ":")
					if len(addrParts) > 0 {
						sessions = append(sessions, telemetry.RDPSession{
							User:  fmt.Sprintf("remote_%s", addrParts[0]), // Use IP as identifier
							ID:    remoteAddr,
							State: "Active Connection",
						})
					}
				}
			}
		}
	}

	return sessions
}

func wmiForRDPSessions() []telemetry.RDPSession {
	// Try to get Win32_LogonSession where LogonType = 10 (RDP)
	cmd := exec.Command("wmic", "path", "Win32_LogonSession", "where", "LogonType=10", "get", "Caption,StartTime", "/format:csv")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	sessions := []telemetry.RDPSession{}
	lines := strings.Split(string(output), "\n")

	for _, line := range lines {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "Node") {
			continue
		}

		parts := strings.Split(line, ",")
		if len(parts) < 3 {
			continue
		}

		username := strings.TrimSpace(parts[1])
		if username != "" && username != "Caption" && !strings.Contains(username, "Caption") {
			sessions = append(sessions, telemetry.RDPSession{
				User:  username,
				State: "Active (WMI)",
			})
		}
	}

	return sessions
}