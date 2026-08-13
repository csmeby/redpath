package config

import (
	"crypto/rand"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
)

type Config struct {
	ServerURL    string `json:"server_url"`
	ScanInterval int    `json:"scan_interval"`
	AgentID      string `json:"agent_id"`
	APIKey       string `json:"api_key"`
}

func DefaultConfig() Config {
	return Config{
		ServerURL:    "http://localhost:8000",
		ScanInterval: 300,
		AgentID:      "",
	}
}

func generateUUID() string {
	b := make([]byte, 16)
	_, err := rand.Read(b)
	if err != nil {
		// fallback to timestamp-based id
		return fmt.Sprintf("agent-%d", os.Getpid())
	}
	b[6] = (b[6] & 0x0f) | 0x40
	b[8] = (b[8] & 0x3f) | 0x80
	return fmt.Sprintf("%08x-%04x-%04x-%04x-%012x",
		b[0:4], b[4:6], b[6:8], b[8:10], b[10:16])
}

func configPath() string {
	// check current working directory first
	if _, err := os.Stat("config.json"); err == nil {
		abs, _ := filepath.Abs("config.json")
		return abs
	}

	// fallback to exe directory
	exe, err := os.Executable()
	if err != nil {
		return "config.json"
	}
	exeDir := filepath.Join(filepath.Dir(exe), "config.json")
	if _, err := os.Stat(exeDir); err == nil {
		return exeDir
	}

	// default to working directory for new configs
	abs, _ := filepath.Abs("config.json")
	return abs
}

func Load() Config {
	cfg := DefaultConfig()

	data, err := os.ReadFile(configPath())
	if err == nil {
		if jsonErr := json.Unmarshal(data, &cfg); jsonErr != nil {
			fmt.Printf("[config] warning: failed to parse config.json: %v\n", jsonErr)
		}
	}

	if cfg.AgentID == "" {
		cfg.AgentID = generateUUID()
		cfg.Save()
		fmt.Printf("[config] generated new agent id: %s\n", cfg.AgentID)
	}

	return cfg
}

func (c *Config) Save() error {
	data, err := json.MarshalIndent(c, "", "  ")
	if err != nil {
		return fmt.Errorf("failed to marshal config: %w", err)
	}
	if err := os.WriteFile(configPath(), data, 0644); err != nil {
		return fmt.Errorf("failed to write config: %w", err)
	}
	return nil
}
