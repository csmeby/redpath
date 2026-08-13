package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"
)

func DiscoverAdmins() []string {
	if runtime.GOOS != "windows" {
		return []string{}
	}

	cmd := exec.Command("net", "localgroup", "administrators")
	output, err := cmd.Output()
	if err != nil {
		fmt.Printf("[discovery] failed to enumerate admins: %v\n", err)
		return []string{}
	}

	lines := strings.Split(string(output), "\n")
	admins := []string{}
	startParsing := false

	for _, line := range lines {
		line = strings.TrimSpace(line)
		if strings.HasPrefix(line, "---") {
			startParsing = true
			continue
		}
		if startParsing && line != "" && !strings.Contains(line, "The command completed successfully") {
			admins = append(admins, line)
		}
	}

	fmt.Printf("[discovery] found %d local admins\n", len(admins))
	return admins
}
