package discovery

import (
	"fmt"
	"os/exec"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

func DiscoverShares(hosts []string) []telemetry.Share {
	if runtime.GOOS != "windows" {
		return []telemetry.Share{}
	}

	shares := []telemetry.Share{}

	for _, host := range hosts {
		cmd := exec.Command("net", "view", "\\\\"+host, "/all")
		output, err := cmd.Output()
		if err != nil {
			continue
		}

		lines := strings.Split(string(output), "\n")
		startParsing := false

		for _, line := range lines {
			line = strings.TrimSpace(line)

			if strings.HasPrefix(line, "---") {
				startParsing = true
				continue
			}

			if !startParsing || line == "" || strings.Contains(line, "The command completed successfully") {
				continue
			}

			parts := strings.Fields(line)
			if len(parts) < 2 {
				continue
			}

			shareName := parts[0]
			if strings.ToLower(parts[1]) != "disk" {
				continue
			}

			share := telemetry.Share{
				Host:      host,
				Name:      shareName,
				Readable:  false,
				Writeable: false,
			}

			// test read access
			readCmd := exec.Command("cmd", "/c", "dir", "\\\\"+host+"\\"+shareName)
			if err := readCmd.Run(); err == nil {
				share.Readable = true
			}

			// test write access by checking if we can list with write intent
			// (simple heuristic: if we can read, check if it's a known writable share name)
			if share.Readable {
				lowerName := strings.ToLower(shareName)
				writableIndicators := []string{"backup", "deploy", "scripts", "public", "drop", "temp", "upload"}
				for _, ind := range writableIndicators {
					if strings.Contains(lowerName, ind) {
						share.Writeable = true
						break
					}
				}
			}

			shares = append(shares, share)
		}
	}

	fmt.Printf("[discovery] found %d shares across %d hosts\n", len(shares), len(hosts))
	return shares
}
