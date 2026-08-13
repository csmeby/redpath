// agent/main.go
package main

import (
	"fmt"
	"net"
	"os"
	"runtime"
	"time"

	"redpath/agent/config"
	"redpath/agent/discovery"
	"redpath/agent/telemetry"
)

func getOutboundIP() string {
	conn, err := net.Dial("udp", "8.8.8.8:80")
	if err != nil {
		return "127.0.0.1"
	}
	defer conn.Close()
	localAddr := conn.LocalAddr().(*net.UDPAddr)
	return localAddr.IP.String()
}

func main() {
	fmt.Println("=== RedPath Agent ===")

	cfg := config.Load()
	fmt.Printf("[main] agent id: %s\n", cfg.AgentID)
	fmt.Printf("[main] server:   %s\n", cfg.ServerURL)
	fmt.Printf("[main] interval: %ds\n", cfg.ScanInterval)
	
	// Check if API key is configured
	if cfg.APIKey == "" {
		fmt.Println("[main] WARNING: No API key configured! Agents must have an API key to register.")
		fmt.Println("[main] Add \"api_key\": \"your-api-key-here\" to config.json")
	}

	hostname, err := os.Hostname()
	if err != nil {
		fmt.Printf("[main] warning: could not get hostname: %v\n", err)
		hostname = "unknown"
	}

	localIP := getOutboundIP()

	machine := telemetry.Machine{
		AgentID:  cfg.AgentID,
		Hostname: hostname,
		Domain:   "local",
		IP:       localIP,
		OS:       runtime.GOOS,
	}

	// Pass API key to Register
	if err := telemetry.Register(cfg.ServerURL, machine, cfg.APIKey); err != nil {
		fmt.Printf("[main] registration failed: %v\n", err)
		fmt.Println("[main] continuing anyway, will retry on next cycle...")
	}

	for {
		fmt.Println("\n[main] starting discovery cycle...")

		// --- Original discovery modules ---

		// 1. discover admins and users
		admins := discovery.DiscoverAdmins()
		users := discovery.DiscoverLoggedInUsers()

		// 2. scan the local subnet for reachable hosts
		reachable := discovery.ScanNetwork(localIP)

		// 3. collect hostnames of reachable hosts for share enumeration
		reachableHosts := []string{}
		for _, r := range reachable {
			reachableHosts = append(reachableHosts, r.Host)
		}

		// 4. discover shares on reachable hosts
		shares := discovery.DiscoverShares(reachableHosts)

		// 5. scan for credential exposure locally
		creds := discovery.ScanCredentials()

		// --- Phase 3 discovery modules ---

		// 6. enumerate Windows services
		services := discovery.DiscoverServices()

		// 7. check security-relevant registry keys
		registryFindings := discovery.CheckRegistry()

		// 8. find high-privilege scheduled tasks
		scheduledTasks := discovery.DiscoverScheduledTasks()

		// 9. enumerate domain group membership
		domainGroups := discovery.DiscoverDomainGroups()

		// 10. list installed software
		installedSoftware := discovery.DiscoverInstalledSoftware()

		// 11. check firewall status and rules
		firewallProfiles, firewallRules := discovery.DiscoverFirewall()

		// 12. detect active/disconnected RDP sessions
		rdpSessions := discovery.DiscoverRDPSessions()

		// 13. detect AV/EDR products
		antiVirus := discovery.DiscoverAntiVirus()

		// 14. check startup persistence
		startupItems := discovery.DiscoverStartupItems()

		// 15. dump DNS cache
		dnsCache := discovery.DiscoverDNSCache()

		// 16. scan environment variables for secrets
		envVars := discovery.DiscoverSensitiveEnvVars()

		// 17. enumerate installed patches
		patches := discovery.DiscoverPatches()

		// --- Assemble and send ---
		envData := telemetry.EnvironmentData{
			AgentID:            cfg.AgentID,
			Hostname:           hostname,
			LocalAdmins:        admins,
			LoggedInUsers:      users,
			ReachableHosts:     reachable,
			Shares:             shares,
			CredentialExposure: creds,

			// Phase 3
			Services:          services,
			RegistryFindings:  registryFindings,
			ScheduledTasks:    scheduledTasks,
			DomainGroups:      domainGroups,
			InstalledSoftware: installedSoftware,
			FirewallProfiles:  firewallProfiles,
			FirewallRules:     firewallRules,
			RDPSessions:       rdpSessions,
			AntiVirus:         antiVirus,
			StartupItems:      startupItems,
			DNSCache:          dnsCache,
			SensitiveEnvVars:  envVars,
			InstalledPatches:  patches,
		}

		// Pass API key to SendEnvironment (if needed)
		if err := telemetry.SendEnvironment(cfg.ServerURL, envData, cfg.APIKey); err != nil {
			fmt.Printf("[main] failed to send environment: %v\n", err)
		}

		// re-register in case IP changed
		machine.IP = getOutboundIP()
		if err := telemetry.Register(cfg.ServerURL, machine, cfg.APIKey); err != nil {
			fmt.Printf("[main] re-registration failed: %v\n", err)
		}

		fmt.Printf("[main] cycle complete. sleeping %ds...\n", cfg.ScanInterval)
		time.Sleep(time.Duration(cfg.ScanInterval) * time.Second)
	}
}