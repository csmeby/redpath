package telemetry

type Machine struct {
	AgentID  string `json:"agent_id"`
	Hostname string `json:"hostname"`
	Domain   string `json:"domain"`
	IP       string `json:"ip"`
	OS       string `json:"os"`
}

type ReachableHost struct {
	Host  string `json:"host"`
	Ports []int  `json:"ports"`
}

type Share struct {
	Host      string `json:"host"`
	Name      string `json:"name"`
	Readable  bool   `json:"readable"`
	Writeable bool   `json:"writeable"`
}

type CredentialExposure struct {
	File    string `json:"file"`
	Account string `json:"account"`
	Keyword string `json:"keyword"`
}

// --- New discovery structs ---

type ServiceInfo struct {
	Name        string `json:"name"`
	Account     string `json:"account"`
	State       string `json:"state"`
	Path        string `json:"path"`
	UnquotedPath bool  `json:"unquoted_path"`
}

type RegistryFinding struct {
	Key      string `json:"key"`
	Value    string `json:"value"`
	Data     string `json:"data"`
	Severity string `json:"severity"`
}

type ScheduledTask struct {
	Name    string `json:"name"`
	RunAs   string `json:"run_as"`
	Status  string `json:"status"`
	Command string `json:"command"`
}

type SoftwareInfo struct {
	Name    string `json:"name"`
	Version string `json:"version"`
}

type FirewallProfile struct {
	Profile string `json:"profile"`
	Enabled bool   `json:"enabled"`
}

type FirewallRule struct {
	Name      string `json:"name"`
	Direction string `json:"direction"`
	Action    string `json:"action"`
	Port      string `json:"port"`
	Enabled   bool   `json:"enabled"`
}

type RDPSession struct {
	User    string `json:"user"`
	ID      string `json:"id"`
	State   string `json:"state"`
}

type AVProduct struct {
	Name   string `json:"name"`
	State  string `json:"state"`
}

type StartupItem struct {
	Name     string `json:"name"`
	Command  string `json:"command"`
	Location string `json:"location"`
}

type DNSEntry struct {
	Name   string `json:"name"`
	Type   string `json:"type"`
	Data   string `json:"data"`
}

type EnvVarFinding struct {
	Name    string `json:"name"`
	Keyword string `json:"keyword"`
}

type PatchInfo struct {
	HotFixID    string `json:"hotfix_id"`
	InstalledOn string `json:"installed_on"`
}

type EnvironmentData struct {
	AgentID            string               `json:"agent_id"`
	Hostname           string               `json:"hostname"`
	LocalAdmins        []string             `json:"local_admins"`
	LoggedInUsers      []string             `json:"logged_in_users"`
	ReachableHosts     []ReachableHost      `json:"reachable_hosts"`
	Shares             []Share              `json:"shares"`
	CredentialExposure []CredentialExposure `json:"credential_exposure"`

	// Phase 3 additions
	Services          []ServiceInfo       `json:"services"`
	RegistryFindings  []RegistryFinding   `json:"registry_findings"`
	ScheduledTasks    []ScheduledTask     `json:"scheduled_tasks"`
	DomainGroups      map[string][]string `json:"domain_groups"`
	InstalledSoftware []SoftwareInfo      `json:"installed_software"`
	FirewallProfiles  []FirewallProfile   `json:"firewall_profiles"`
	FirewallRules     []FirewallRule      `json:"firewall_rules"`
	RDPSessions       []RDPSession        `json:"rdp_sessions"`
	AntiVirus         []AVProduct         `json:"antivirus"`
	StartupItems      []StartupItem       `json:"startup_items"`
	DNSCache          []DNSEntry          `json:"dns_cache"`
	SensitiveEnvVars  []EnvVarFinding     `json:"sensitive_env_vars"`
	InstalledPatches  []PatchInfo         `json:"installed_patches"`
}
