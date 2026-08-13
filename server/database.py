from sqlalchemy import create_engine, Column, Integer, String, Boolean, ForeignKey, Table, Text, DateTime, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime

Base = declarative_base()

# --- Tenant models ---

class Tenant(Base):
    __tablename__ = 'tenants'
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, nullable=False)
    api_key_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    machines = relationship("Machine", back_populates="tenant", cascade="all, delete-orphan")
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    credentials = relationship("Credential", back_populates="tenant", cascade="all, delete-orphan")
    dashboard_users = relationship("TenantUser", back_populates="tenant", cascade="all, delete-orphan")

class TenantUser(Base):
    __tablename__ = 'tenant_users'
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    email = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    display_name = Column(String, nullable=True)
    role = Column(String, default="viewer")  # admin | viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="dashboard_users")

    __table_args__ = (
        UniqueConstraint('tenant_id', 'email', name='uq_tenant_email'),
    )


# Many-to-Many relationship for network connections
connections = Table('connections', Base.metadata,
    Column('source_machine_id', Integer, ForeignKey('machines.id')),
    Column('target_machine_id', Integer, ForeignKey('machines.id')),
    Column('port', Integer)
)

class Machine(Base):
    __tablename__ = 'machines'
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    agent_id = Column(String, nullable=True)
    hostname = Column(String)
    domain = Column(String)
    ip = Column(String)
    os = Column(String)
    
    tenant = relationship("Tenant", back_populates="machines")

    # Relationships
    local_admins = relationship("User", secondary="machine_admins")
    logged_in_users = relationship("User", secondary="machine_users")
    shares = relationship("Share", back_populates="machine")

    services = relationship("Service", back_populates="machine", cascade="all, delete-orphan")
    registry_findings = relationship("RegistryFinding", back_populates="machine", cascade="all, delete-orphan")
    scheduled_tasks = relationship("ScheduledTask", back_populates="machine", cascade="all, delete-orphan")
    installed_software = relationship("InstalledSoftware", back_populates="machine", cascade="all, delete-orphan")
    firewall_profiles = relationship("FirewallProfile", back_populates="machine", cascade="all, delete-orphan")
    firewall_rules = relationship("FirewallRule", back_populates="machine", cascade="all, delete-orphan")
    rdp_sessions = relationship("RDPSession", back_populates="machine", cascade="all, delete-orphan")
    av_products = relationship("AVProduct", back_populates="machine", cascade="all, delete-orphan")
    startup_items = relationship("StartupItem", back_populates="machine", cascade="all, delete-orphan")
    dns_entries = relationship("DNSEntry", back_populates="machine", cascade="all, delete-orphan")
    env_var_findings = relationship("EnvVarFinding", back_populates="machine", cascade="all, delete-orphan")
    installed_patches = relationship("PatchInfo", back_populates="machine", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint('tenant_id', 'agent_id', name='uq_tenant_agent'),
        UniqueConstraint('tenant_id', 'hostname', name='uq_tenant_hostname'),
    )

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    username = Column(String)
    domain = Column(String)

    tenant = relationship("Tenant", back_populates="users")

    __table_args__ = (
        UniqueConstraint('tenant_id', 'username', name='uq_tenant_username'),
    )

class MachineAdmin(Base):
    __tablename__ = 'machine_admins'
    machine_id = Column(Integer, ForeignKey('machines.id'), primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), primary_key=True)

class MachineUser(Base):
    __tablename__ = 'machine_users'
    machine_id = Column(Integer, ForeignKey('machines.id'), primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), primary_key=True)

class Share(Base):
    __tablename__ = 'shares'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    name = Column(String)
    is_writable = Column(Boolean)
    
    machine = relationship("Machine", back_populates="shares")

class Credential(Base):
    __tablename__ = 'credentials'
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    account = Column(String)
    location = Column(String)
    keyword = Column(String, nullable=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))

    tenant = relationship("Tenant", back_populates="credentials")

# --- Phase 3 models ---

class Service(Base):
    __tablename__ = 'services'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    account = Column(String, nullable=True)
    state = Column(String, nullable=True)
    path = Column(String, nullable=True)
    unquoted_path = Column(Boolean, default=False)
    machine = relationship("Machine", back_populates="services")

class RegistryFinding(Base):
    __tablename__ = 'registry_findings'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    key = Column(String)
    value = Column(String, nullable=True)
    data = Column(String, nullable=True)
    severity = Column(String, default="medium")
    machine = relationship("Machine", back_populates="registry_findings")

class ScheduledTask(Base):
    __tablename__ = 'scheduled_tasks'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    run_as = Column(String, nullable=True)
    status = Column(String, nullable=True)
    command = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="scheduled_tasks")

class DomainGroupMember(Base):
    __tablename__ = 'domain_group_members'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    group_name = Column(String)
    member = Column(String)

class InstalledSoftware(Base):
    __tablename__ = 'installed_software'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    version = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="installed_software")

class FirewallProfile(Base):
    __tablename__ = 'firewall_profiles'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    profile = Column(String)
    enabled = Column(Boolean, default=True)
    machine = relationship("Machine", back_populates="firewall_profiles")

class FirewallRule(Base):
    __tablename__ = 'firewall_rules'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    direction = Column(String, nullable=True)
    action = Column(String, nullable=True)
    port = Column(String, nullable=True)
    enabled = Column(Boolean, default=True)
    machine = relationship("Machine", back_populates="firewall_rules")

class RDPSession(Base):
    __tablename__ = 'rdp_sessions'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    user = Column(String)
    session_id = Column(String, nullable=True)
    state = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="rdp_sessions")

class AVProduct(Base):
    __tablename__ = 'av_products'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    state = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="av_products")

class StartupItem(Base):
    __tablename__ = 'startup_items'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    command = Column(String, nullable=True)
    location = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="startup_items")

class DNSEntry(Base):
    __tablename__ = 'dns_entries'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    type = Column(String, nullable=True)
    data = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="dns_entries")

class EnvVarFinding(Base):
    __tablename__ = 'env_var_findings'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    name = Column(String)
    keyword = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="env_var_findings")

class PatchInfo(Base):
    __tablename__ = 'patch_info'
    id = Column(Integer, primary_key=True)
    machine_id = Column(Integer, ForeignKey('machines.id'))
    tenant_id = Column(Integer, ForeignKey('tenants.id'), nullable=False)
    hotfix_id = Column(String)
    installed_on = Column(String, nullable=True)
    machine = relationship("Machine", back_populates="installed_patches")

# Database setup
# engine = create_engine('postgresql://user:password@localhost/redpath')
engine = create_engine('sqlite:///redpath.db')
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
