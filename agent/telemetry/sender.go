// agent/telemetry/sender.go
package telemetry

import (
	"bytes"
	"encoding/json"
	"fmt"
	"net/http"
	"time"
)

var httpClient = &http.Client{
	Timeout: 10 * time.Second,
}

func Register(serverURL string, machine Machine, apiKey string) error {
	data, err := json.Marshal(machine)
	if err != nil {
		return fmt.Errorf("failed to marshal machine: %w", err)
	}

	req, err := http.NewRequest("POST", serverURL+"/agent/register", bytes.NewBuffer(data))
	if err != nil {
		return fmt.Errorf("failed to create request: %w", err)
	}
	
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-API-Key", apiKey)
	
	resp, err := httpClient.Do(req)
	if err != nil {
		return fmt.Errorf("failed to register: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		return fmt.Errorf("registration returned status %d", resp.StatusCode)
	}

	fmt.Println("[telemetry] registered successfully")
	return nil
}

func SendEnvironment(serverURL string, data EnvironmentData, apiKey string) error {
	payload, err := json.Marshal(data)
	if err != nil {
		return fmt.Errorf("failed to marshal environment data: %w", err)
	}

	req, err := http.NewRequest("POST", serverURL+"/agent/environment", bytes.NewBuffer(payload))
	if err != nil {
		return fmt.Errorf("failed to create request: %w", err)
	}
	
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-API-Key", apiKey)
	
	resp, err := httpClient.Do(req)
	if err != nil {
		return fmt.Errorf("failed to send environment: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		return fmt.Errorf("environment ingestion returned status %d", resp.StatusCode)
	}

	fmt.Println("[telemetry] environment data sent successfully")
	return nil
}