package discovery

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"strings"

	"redpath/agent/telemetry"
)

var scanDirs = []string{
	`C:\scripts`,
	`C:\deploy`,
	`C:\backup`,
	`C:\Users`,
}

var credentialPatterns = []string{
	"password=",
	"pwd=",
	"db_password=",
	"api_key=",
	"secret=",
	"connectionstring=",
}

var targetExtensions = map[string]bool{
	".ps1":  true,
	".bat":  true,
	".cmd":  true,
	".env":  true,
	".ini":  true,
	".conf": true,
	".cfg":  true,
	".json": true,
	".xml":  true,
	".yaml": true,
	".yml":  true,
	".txt":  true,
}

func ScanCredentials() []telemetry.CredentialExposure {
	if runtime.GOOS != "windows" {
		return []telemetry.CredentialExposure{}
	}

	results := []telemetry.CredentialExposure{}

	for _, dir := range scanDirs {
		if _, err := os.Stat(dir); os.IsNotExist(err) {
			continue
		}

		err := filepath.Walk(dir, func(path string, info os.FileInfo, err error) error {
			if err != nil {
				return nil // skip inaccessible
			}
			if info.IsDir() {
				// skip deep directories to keep scan fast
				depth := strings.Count(path[len(dir):], string(os.PathSeparator))
				if depth > 3 {
					return filepath.SkipDir
				}
				return nil
			}

			// skip large files (> 1MB)
			if info.Size() > 1024*1024 {
				return nil
			}

			ext := strings.ToLower(filepath.Ext(path))
			if !targetExtensions[ext] {
				return nil
			}

			found := scanFileForCredentials(path)
			results = append(results, found...)
			return nil
		})

		if err != nil {
			fmt.Printf("[discovery] error walking %s: %v\n", dir, err)
		}
	}

	fmt.Printf("[discovery] found %d credential exposures\n", len(results))
	return results
}

func scanFileForCredentials(path string) []telemetry.CredentialExposure {
	file, err := os.Open(path)
	if err != nil {
		return nil
	}
	defer file.Close()

	results := []telemetry.CredentialExposure{}
	scanner := bufio.NewScanner(file)

	for scanner.Scan() {
		line := strings.ToLower(scanner.Text())
		for _, pattern := range credentialPatterns {
			if strings.Contains(line, pattern) {
				// try to extract account name from context
				account := extractAccount(scanner.Text(), pattern)
				results = append(results, telemetry.CredentialExposure{
					File:    path,
					Account: account,
					Keyword: pattern,
				})
				break // one match per line
			}
		}
	}

	return results
}

func extractAccount(line string, keyword string) string {
	// look for common patterns like username=xxx or user: xxx near the password line
	lowerLine := strings.ToLower(line)

	for _, prefix := range []string{"user=", "username=", "account=", "user:", "login="} {
		if idx := strings.Index(lowerLine, prefix); idx >= 0 {
			val := strings.TrimSpace(line[idx+len(prefix):])
			if semi := strings.IndexAny(val, ";,\t "); semi > 0 {
				val = val[:semi]
			}
			return val
		}
	}

	// fallback: return the part after the keyword
	if idx := strings.Index(lowerLine, keyword); idx >= 0 {
		rest := strings.TrimSpace(line[idx+len(keyword):])
		if len(rest) > 40 {
			rest = rest[:40] + "..."
		}
		return "(embedded: " + rest + ")"
	}

	return "unknown"
}
