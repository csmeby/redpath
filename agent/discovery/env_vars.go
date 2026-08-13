package discovery

import (
	"fmt"
	"os"
	"strings"

	"redpath/agent/telemetry"
)

var sensitiveKeywords = []string{
	"PASSWORD",
	"PASSWD",
	"SECRET",
	"TOKEN",
	"API_KEY",
	"APIKEY",
	"CONN_STR",
	"CONNECTION_STRING",
	"DATABASE_URL",
	"DB_PASS",
	"AWS_SECRET",
	"AZURE_KEY",
	"GCP_KEY",
	"PRIVATE_KEY",
	"ENCRYPTION_KEY",
	"AUTH_TOKEN",
	"ACCESS_KEY",
	"SMTP_PASS",
}

func DiscoverSensitiveEnvVars() []telemetry.EnvVarFinding {
	findings := []telemetry.EnvVarFinding{}

	for _, env := range os.Environ() {
		parts := strings.SplitN(env, "=", 2)
		if len(parts) < 2 {
			continue
		}

		name := parts[0]
		nameUpper := strings.ToUpper(name)

		for _, keyword := range sensitiveKeywords {
			if strings.Contains(nameUpper, keyword) {
				findings = append(findings, telemetry.EnvVarFinding{
					Name:    name,
					Keyword: keyword,
				})
				break
			}
		}
	}

	if len(findings) > 0 {
		fmt.Printf("[discovery] WARNING: found %d sensitive environment variables\n", len(findings))
	} else {
		fmt.Println("[discovery] no sensitive environment variables detected")
	}

	return findings
}
