# server/fake_data_tenant.py
import sqlite3
import uuid
import random
from datetime import datetime

def create_fake_data():
    conn = sqlite3.connect('redpath.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM tenants WHERE slug = 'connor'")
    result = cursor.fetchone()
    if not result:
        print("Connor tenant not found!")
        conn.close()
        return
    
    tenant_id = result[0]
    print(f"Using Connor tenant ID: {tenant_id}")
    
    # Create fake machines
    machines = [
        {'hostname': 'DESKTOP-001', 'domain': 'WORKGROUP', 'ip': '192.168.1.101', 'os': 'Windows 10 Pro'},
        {'hostname': 'DESKTOP-002', 'domain': 'WORKGROUP', 'ip': '192.168.1.102', 'os': 'Windows 11 Pro'},
        {'hostname': 'LAPTOP-001', 'domain': 'WORKGROUP', 'ip': '192.168.1.105', 'os': 'Windows 10 Enterprise'},
        {'hostname': 'SERVER-FS01', 'domain': 'CORP.LOCAL', 'ip': '192.168.1.201', 'os': 'Windows Server 2019'},
        {'hostname': 'SERVER-DB01', 'domain': 'CORP.LOCAL', 'ip': '192.168.1.202', 'os': 'Windows Server 2022'},
        {'hostname': 'SERVER-WEB01', 'domain': 'CORP.LOCAL', 'ip': '192.168.1.203', 'os': 'Windows Server 2019'},
        {'hostname': 'DC-01', 'domain': 'CORP.LOCAL', 'ip': '192.168.1.10', 'os': 'Windows Server 2022'},
        {'hostname': 'WORKSTATION-001', 'domain': 'CORP.LOCAL', 'ip': '192.168.1.50', 'os': 'Windows 11 Enterprise'},
    ]
    
    machine_ids = {}
    for m in machines:
        cursor.execute("""
            INSERT INTO machines (agent_id, hostname, domain, ip, os, tenant_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (str(uuid.uuid4()), m['hostname'], m['domain'], m['ip'], m['os'], tenant_id))
        machine_ids[m['hostname']] = cursor.lastrowid
        print(f"Created machine: {m['hostname']}")
    
    # Create fake users
    users = [
        {'username': 'jsmith', 'domain': 'CORP.LOCAL'},
        {'username': 'mjohnson', 'domain': 'CORP.LOCAL'},
        {'username': 'awilson', 'domain': 'CORP.LOCAL'},
        {'username': 'administrator', 'domain': 'CORP.LOCAL'},
        {'username': 'svc_backup', 'domain': 'CORP.LOCAL'},
        {'username': 'svc_sql', 'domain': 'CORP.LOCAL'},
        {'username': 'bthomas', 'domain': 'WORKGROUP'},
    ]
    
    user_ids = {}
    for u in users:
        cursor.execute("""
            INSERT INTO users (username, domain, tenant_id)
            VALUES (?, ?, ?)
        """, (u['username'], u['domain'], tenant_id))
        user_ids[u['username']] = cursor.lastrowid
        print(f"Created user: {u['username']}")
    
    # Create admin relationships
    admin_relations = [
        ('DC-01', 'administrator'),
        ('SERVER-FS01', 'administrator'),
        ('SERVER-DB01', 'svc_sql'),
        ('SERVER-WEB01', 'svc_backup'),
        ('WORKSTATION-001', 'jsmith'),
        ('DESKTOP-001', 'jsmith'),
        ('DESKTOP-002', 'mjohnson'),
        ('LAPTOP-001', 'awilson'),
        ('SERVER-FS01', 'bthomas'),
    ]
    
    for machine_name, username in admin_relations:
        cursor.execute("""
            INSERT INTO machine_admins (machine_id, user_id)
            VALUES (?, ?)
        """, (machine_ids[machine_name], user_ids[username]))
        print(f"  {username} is admin on {machine_name}")
    
    # Create logged-in sessions
    logged_in = [
        ('DESKTOP-001', 'jsmith'),
        ('DESKTOP-002', 'mjohnson'),
        ('LAPTOP-001', 'awilson'),
        ('WORKSTATION-001', 'jsmith'),
        ('SERVER-FS01', 'administrator'),
        ('SERVER-DB01', 'svc_sql'),
    ]
    
    for machine_name, username in logged_in:
        cursor.execute("""
            INSERT INTO machine_users (machine_id, user_id)
            VALUES (?, ?)
        """, (machine_ids[machine_name], user_ids[username]))
        print(f"  {username} logged into {machine_name}")
    
    # Create network connections
    connections = [
        ('DESKTOP-001', 'SERVER-FS01', 445),
        ('DESKTOP-001', 'SERVER-WEB01', 80),
        ('DESKTOP-002', 'SERVER-FS01', 445),
        ('LAPTOP-001', 'SERVER-WEB01', 443),
        ('WORKSTATION-001', 'SERVER-DB01', 1433),
        ('SERVER-WEB01', 'SERVER-DB01', 1433),
        ('SERVER-FS01', 'DC-01', 445),
        ('DESKTOP-001', 'DC-01', 3389),
    ]
    
    for src, tgt, port in connections:
        cursor.execute("""
            INSERT INTO connections (source_machine_id, target_machine_id, port)
            VALUES (?, ?, ?)
        """, (machine_ids[src], machine_ids[tgt], port))
        print(f"  {src} -> {tgt}:{port}")
    
    # Add fake services
    services = [
        ('SERVER-FS01', 'FileServerSvc', 'LocalSystem', 'Running', 'C:\\Windows\\System32\\filesvc.exe', 0),
        ('SERVER-DB01', 'SQLService', 'NT SERVICE\\MSSQLSERVER', 'Running', 'C:\\Program Files\\Microsoft SQL Server\\MSSQL\\Binn\\sqlservr.exe', 0),
        ('SERVER-WEB01', 'IIS', 'LocalSystem', 'Running', 'C:\\Windows\\System32\\inetsrv\\w3wp.exe', 0),
        ('SERVER-WEB01', 'BackupSvc', 'CORP\\svc_backup', 'Running', 'C:\\Program Files\\Backup\\backup.exe', 1),  # Unquoted path
    ]
    
    for machine_name, name, account, state, path, unquoted in services:
        cursor.execute("""
            INSERT INTO services (machine_id, name, account, state, path, unquoted_path, tenant_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (machine_ids[machine_name], name, account, state, path, unquoted, tenant_id))
        print(f"  Added service {name} on {machine_name}")
    
    # Add fake AV products
    av_products = [
        ('DESKTOP-001', 'Windows Defender', 'Enabled, Up-to-date'),
        ('DESKTOP-002', 'Windows Defender', 'Enabled, Up-to-date'),
        ('LAPTOP-001', 'Windows Defender', 'Enabled, Out-of-date'),
        ('WORKSTATION-001', 'Windows Defender', 'Disabled'),
        ('SERVER-FS01', 'Windows Defender', 'Enabled, Up-to-date'),
        ('DC-01', 'Windows Defender', 'Enabled, Up-to-date'),
    ]
    
    for machine_name, name, state in av_products:
        cursor.execute("""
            INSERT INTO av_products (machine_id, name, state, tenant_id)
            VALUES (?, ?, ?, ?)
        """, (machine_ids[machine_name], name, state, tenant_id))
        print(f"  Added AV {name} on {machine_name}")
    
    # Add fake registry findings
    registry_findings = [
        ('DESKTOP-001', 'HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon', 'DefaultPassword', 'Winter2024!', 'critical'),
        ('WORKSTATION-001', 'HKLM\\SYSTEM\\CurrentControlSet\\Control\\Lsa', 'RunAsPPL', '0x0', 'high'),
    ]
    
    for machine_name, key, value, data, severity in registry_findings:
        cursor.execute("""
            INSERT INTO registry_findings (machine_id, key, value, data, severity, tenant_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (machine_ids[machine_name], key, value, data, severity, tenant_id))
        print(f"  Added registry finding on {machine_name}")
    
    # Add fake credentials
    credentials = [
        ('DESKTOP-001', 'jsmith', 'C:\\Users\\jsmith\\Documents\\passwords.txt', 'password='),
        ('WORKSTATION-001', 'administrator', 'C:\\scripts\\backup.ps1', 'password='),
        ('SERVER-FS01', 'svc_backup', 'D:\\Backups\\creds.txt', 'password='),
    ]
    
    for machine_name, account, location, keyword in credentials:
        cursor.execute("""
            INSERT INTO credentials (account, location, keyword, machine_id, tenant_id)
            VALUES (?, ?, ?, ?, ?)
        """, (account, location, keyword, machine_ids[machine_name], tenant_id))
        print(f"  Added credential on {machine_name}")
    
    conn.commit()
    conn.close()
    
    print("\n" + "="*50)
    print("FAKE DATA CREATED SUCCESSFULLY!")
    print("="*50)
    print(f"Created {len(machines)} machines for tenant {tenant_id}")
    print("Restart your server and refresh the dashboard to see the data!")

if __name__ == "__main__":
    create_fake_data()