package discovery

import (
	"fmt"
	"net"
	"strings"
	"sync"
	"time"

	"redpath/agent/telemetry"
)

// lateral movement ports
var LateralPorts = []int{
	445,  // SMB
	3389, // RDP
	5985, // WinRM
	22,   // SSH
	1433, // MSSQL
	3306, // MySQL
	5432, // PostgreSQL
}

func DiscoverSubnetHosts(localIP string) []string {
	parts := strings.Split(localIP, ".")
	if len(parts) != 4 {
		fmt.Printf("[discovery] invalid ip format for subnet scan: %s\n", localIP)
		return []string{}
	}

	subnet := strings.Join(parts[:3], ".")
	hosts := []string{}
	var mu sync.Mutex
	var wg sync.WaitGroup

	for i := 1; i <= 254; i++ {
		ip := fmt.Sprintf("%s.%d", subnet, i)
		if ip == localIP {
			continue
		}

		wg.Add(1)
		go func(target string) {
			defer wg.Done()
			conn, err := net.DialTimeout("tcp", target+":445", 300*time.Millisecond)
			if err == nil {
				conn.Close()
				mu.Lock()
				hosts = append(hosts, target)
				mu.Unlock()
				return
			}
			// also try ICMP-like via common ports
			conn, err = net.DialTimeout("tcp", target+":135", 300*time.Millisecond)
			if err == nil {
				conn.Close()
				mu.Lock()
				hosts = append(hosts, target)
				mu.Unlock()
			}
		}(ip)
	}

	wg.Wait()
	fmt.Printf("[discovery] found %d hosts on subnet %s.0/24\n", len(hosts), subnet)
	return hosts
}

func TestReachability(host string, ports []int) telemetry.ReachableHost {
	reachable := telemetry.ReachableHost{Host: host, Ports: []int{}}

	for _, port := range ports {
		address := fmt.Sprintf("%s:%d", host, port)
		conn, err := net.DialTimeout("tcp", address, 500*time.Millisecond)
		if err == nil {
			reachable.Ports = append(reachable.Ports, port)
			conn.Close()
		}
	}

	return reachable
}

func ScanNetwork(localIP string) []telemetry.ReachableHost {
	hosts := DiscoverSubnetHosts(localIP)
	results := []telemetry.ReachableHost{}

	var wg sync.WaitGroup
	var mu sync.Mutex

	for _, h := range hosts {
		wg.Add(1)
		go func(host string) {
			defer wg.Done()
			res := TestReachability(host, LateralPorts)
			if len(res.Ports) > 0 {
				mu.Lock()
				results = append(results, res)
				mu.Unlock()
			}
		}(h)
	}

	wg.Wait()
	fmt.Printf("[discovery] %d hosts have open lateral movement ports\n", len(results))
	return results
}
