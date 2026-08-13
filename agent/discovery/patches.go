package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverPatches() []telemetry.PatchInfo {
	if runtime.GOOS != "windows" {
		return []telemetry.PatchInfo{}
	}

	cmd := exec.Command("wmic", "qfe", "get", "HotFixID,InstalledOn", "/format:csv")
	output, err := cmd.Output()
	if err != nil {
		fmt.Printf("[discovery] failed to enumerate patches: %v\n", err)
		return []telemetry.PatchInfo{}
	}

	patches := []telemetry.PatchInfo{}
	lines := strings.Split(string(output), "\n")

	for _, line := range lines {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "Node") {
			continue
		}

		// CSV: Node,HotFixID,InstalledOn
		parts := strings.SplitN(line, ",", 3)
		if len(parts) < 3 {
			continue
		}

		hotfixID := strings.TrimSpace(parts[1])
		installedOn := strings.TrimSpace(parts[2])

		if hotfixID == "" {
			continue
		}

		patches = append(patches, telemetry.PatchInfo{
			HotFixID:    hotfixID,
			InstalledOn: installedOn,
		})
	}

	fmt.Printf("[discovery] found %d installed patches\n", len(patches))
	return patches
}
