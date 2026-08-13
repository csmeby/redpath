package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

// High-privilege accounts we care about
var highPrivAccounts = []string{
	"system", "localsystem", "nt authority\\system",
	"administrator", "domain admins",
}

func DiscoverScheduledTasks() []telemetry.ScheduledTask {
    if runtime.GOOS != "windows" {
        return []telemetry.ScheduledTask{}
    }

    cmd := exec.Command("schtasks", "/query", "/fo", "LIST", "/v")
    output, err := cmd.Output()
    if err != nil {
        fmt.Printf("[discovery] failed to enumerate scheduled tasks: %v\n", err)
        return []telemetry.ScheduledTask{}
    }

    tasks := []telemetry.ScheduledTask{}
    lines := strings.Split(string(output), "\n")
    
    var currentTask telemetry.ScheduledTask
    for _, line := range lines {
        line = strings.TrimSpace(line)
        
        if strings.HasPrefix(line, "TaskName:") {
            if currentTask.Name != "" {
                tasks = append(tasks, currentTask)
            }
            currentTask = telemetry.ScheduledTask{
                Name: strings.TrimSpace(strings.TrimPrefix(line, "TaskName:")),
            }
        } else if strings.HasPrefix(line, "Run As User:") {
            currentTask.RunAs = strings.TrimSpace(strings.TrimPrefix(line, "Run As User:"))
        } else if strings.HasPrefix(line, "Status:") {
            currentTask.Status = strings.TrimSpace(strings.TrimPrefix(line, "Status:"))
        } else if strings.HasPrefix(line, "Task To Run:") {
            currentTask.Command = strings.TrimSpace(strings.TrimPrefix(line, "Task To Run:"))
        }
    }
    
    if currentTask.Name != "" {
        tasks = append(tasks, currentTask)
    }
    
    filtered := []telemetry.ScheduledTask{}
    
    // Comprehensive list of Microsoft/Windows task paths to exclude
    excludedPaths := []string{
        "\\Microsoft\\",
        "\\Windows\\",
        "\\Adobe\\",
        "\\Google\\",
        "\\Mozilla\\",
        "\\OfficeSoftwareProtectionPlatform\\",
        "\\MicrosoftOffice\\",
        "\\OneDrive\\",
        "\\Edge\\",
        "\\Chrome\\",
        "\\Firefox\\",
    }
    
    // Common Microsoft task names to exclude
    excludedTaskNames := []string{
        "scheduleddefender",
        "windows defender",
        "microsoft",
        "windowsupdate",
        "office",
        "adobe",
        "googleupdate",
        "chromium",
        "edge",
        "onedrive",
        "creative cloud",
        "dropbox",
        "teamviewer",
        "skype",
        "spotify",
        "discord",
        "slack",
        "zoom",
    }
    
    // System paths in the command that indicate Microsoft tasks
    excludedCommandPaths := []string{
        "\\System32\\",
        "\\SysWOW64\\",
        "\\Windows\\",
        "\\Microsoft.NET\\",
        "\\Program Files\\Windows",
        "\\Program Files (x86)\\Windows",
    }
    
    for _, task := range tasks {
        taskLower := strings.ToLower(task.Name)
        commandLower := strings.ToLower(task.Command)
        
        // Skip if task path is in excluded list
        skip := false
        for _, path := range excludedPaths {
            if strings.Contains(taskLower, strings.ToLower(path)) {
                skip = true
                break
            }
        }
        
        if skip {
            continue
        }
        
        // Skip if task name matches excluded patterns
        for _, name := range excludedTaskNames {
            if strings.Contains(taskLower, name) {
                skip = true
                break
            }
        }
        
        if skip {
            continue
        }
        
        // Skip if command contains system paths (likely Microsoft tasks)
        for _, cmdPath := range excludedCommandPaths {
            if strings.Contains(commandLower, strings.ToLower(cmdPath)) {
                skip = true
                break
            }
        }
        
        if skip {
            continue
        }
        
        if isHighPriv(task.RunAs) {
            filtered = append(filtered, task)
        }
    }
    
    fmt.Printf("[discovery] found %d high-privilege scheduled tasks (filtered from %d total)\n", 
        len(filtered), len(tasks))
    return filtered
}

func findColumn(header []string, name string) int {
	for i, h := range header {
		if strings.EqualFold(strings.TrimSpace(h), name) {
			return i
		}
	}
	return -1
}

func isHighPriv(account string) bool {
	lower := strings.ToLower(account)
	for _, priv := range highPrivAccounts {
		if strings.Contains(lower, priv) {
			return true
		}
	}
	// Domain service accounts
	if strings.Contains(lower, "\\") && !strings.Contains(lower, "users") {
		return true
	}
	return false
}
