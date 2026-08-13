package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"
)

func DiscoverLoggedInUsers() []string {
	if runtime.GOOS != "windows" {
		return []string{}
	}

	// Try multiple methods in order
	users := queryUserForLoggedInUsers()
	if len(users) > 0 {
		fmt.Printf("[discovery] found %d logged-in users via query user\n", len(users))
		return users
	}

	users = qwinstaForLoggedInUsers()
	if len(users) > 0 {
		fmt.Printf("[discovery] found %d logged-in users via qwinsta\n", len(users))
		return users
	}

	users = netSessionsForLoggedInUsers()
	if len(users) > 0 {
		fmt.Printf("[discovery] found %d logged-in users via net sessions\n", len(users))
		return users
	}

	users = wmiForLoggedInUsers()
	if len(users) > 0 {
		fmt.Printf("[discovery] found %d logged-in users via WMI\n", len(users))
		return users
	}

	fmt.Println("[discovery] no logged-in users found via any method")
	return []string{}
}

func queryUserForLoggedInUsers() []string {
	cmd := exec.Command("query", "user")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	users := []string{}
	lines := strings.Split(string(output), "\n")

	for i, line := range lines {
		if i == 0 || strings.TrimSpace(line) == "" {
			continue
		}
		fields := strings.Fields(line)
		if len(fields) > 0 {
			username := strings.TrimPrefix(fields[0], ">")
			if username != "" && username != "USERNAME" {
				users = append(users, username)
			}
		}
	}

	return users
}

func qwinstaForLoggedInUsers() []string {
	cmd := exec.Command("qwinsta")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	users := []string{}
	lines := strings.Split(string(output), "\n")

	for i, line := range lines {
		if i == 0 || strings.TrimSpace(line) == "" {
			continue
		}
		fields := strings.Fields(line)
		if len(fields) >= 2 {
			username := fields[1]
			// Skip non-user entries
			if username != "" && username != "USERNAME" && 
			   username != "services" && username != "console" {
				users = append(users, username)
			}
		}
	}

	return users
}

func netSessionsForLoggedInUsers() []string {
	cmd := exec.Command("net", "session")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	users := []string{}
	lines := strings.Split(string(output), "\n")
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

		// Format: \\COMPUTERNAME   USERNAME   IDLE TIME   LOGON TIME
		fields := strings.Fields(line)
		if len(fields) >= 2 {
			username := fields[1]
			// Remove any leading backslashes
			username = strings.TrimPrefix(username, "\\\\")
			if username != "" && !strings.Contains(username, "\\") && 
			   !strings.Contains(strings.ToLower(username), "computer") {
				users = append(users, username)
			}
		}
	}

	return users
}

func wmiForLoggedInUsers() []string {
	// Get users from Win32_ComputerSystem (gives interactive users)
	cmd := exec.Command("wmic", "computersystem", "get", "username", "/format:csv")
	output, err := cmd.Output()
	if err != nil {
		// Fall back to checking for explorer.exe
		return checkExplorerForUsers()
	}

	users := []string{}
	lines := strings.Split(string(output), "\n")

	for _, line := range lines {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "Node") {
			continue
		}

		parts := strings.Split(line, ",")
		if len(parts) < 2 {
			continue
		}

		username := strings.TrimSpace(parts[1])
		if username != "" && username != "USERNAME" {
			// Extract just the username (remove domain if present)
			if strings.Contains(username, "\\") {
				userParts := strings.Split(username, "\\")
				username = userParts[len(userParts)-1]
			}
			users = append(users, username)
		}
	}

	if len(users) == 0 {
		return checkExplorerForUsers()
	}

	return users
}

func checkExplorerForUsers() []string {
	// Check if explorer.exe is running (indicates logged-in user)
	cmd := exec.Command("tasklist", "/fi", "imagename eq explorer.exe", "/fo", "csv", "/nh")
	output, err := cmd.Output()
	if err != nil {
		return nil
	}

	if strings.Contains(string(output), "explorer.exe") {
		// We know someone is logged in, but not who
		// Try to get the username from environment
		whoami := exec.Command("whoami")
		whoamiOutput, err := whoami.Output()
		if err == nil {
			username := strings.TrimSpace(string(whoamiOutput))
			if strings.Contains(username, "\\") {
				userParts := strings.Split(username, "\\")
				username = userParts[len(userParts)-1]
			}
			return []string{username}
		}
		return []string{"interactive_user"}
	}

	return nil
}