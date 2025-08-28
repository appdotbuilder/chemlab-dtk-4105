from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime
from datetime import date as Date
from typing import Optional, List, Dict, Any
from enum import Enum
import uuid


# Enums for database constraints
class UserRole(str, Enum):
    admin = "admin"
    kepala_lab = "kepala_lab"
    laboran = "laboran"
    dosen = "dosen"
    mahasiswa = "mahasiswa"


class EquipmentStatus(str, Enum):
    available = "available"
    in_use = "in_use"
    maintenance = "maintenance"
    decommissioned = "decommissioned"


class LoanStatus(str, Enum):
    pending = "pending"
    needs_head_approval = "needs_head_approval"
    approved = "approved"
    rejected = "rejected"
    cancelled = "cancelled"
    in_use = "in_use"
    returned = "returned"
    late = "late"


class MaintenanceType(str, Enum):
    maintenance = "maintenance"
    calibration = "calibration"
    repair = "repair"


# Persistent models (stored in database)
class User(SQLModel, table=True):
    __tablename__ = "users"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str = Field(max_length=100)
    email: str = Field(unique=True, max_length=255)
    role: UserRole
    password_hash: str = Field(max_length=255)
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)
    npm: Optional[str] = Field(default=None, max_length=20)  # Student ID
    nip: Optional[str] = Field(default=None, max_length=20)  # Staff ID
    phone: Optional[str] = Field(default=None, max_length=20)
    lab_id: Optional[str] = Field(default=None, foreign_key="labs.id")
    must_change_password: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    lab: Optional["Lab"] = Relationship(back_populates="users")
    borrowed_loans: List["Loan"] = Relationship(
        back_populates="borrower", sa_relationship_kwargs={"foreign_keys": "Loan.borrower_id"}
    )
    supervised_loans: List["Loan"] = Relationship(
        back_populates="supervisor", sa_relationship_kwargs={"foreign_keys": "Loan.supervisor_id"}
    )
    approved_loans: List["Loan"] = Relationship(
        back_populates="approved_by_user", sa_relationship_kwargs={"foreign_keys": "Loan.approved_by"}
    )
    head_approved_loans: List["Loan"] = Relationship(
        back_populates="head_approved_by_user", sa_relationship_kwargs={"foreign_keys": "Loan.head_approved_by"}
    )
    checkout_loans: List["Loan"] = Relationship(
        back_populates="checkout_by_user", sa_relationship_kwargs={"foreign_keys": "Loan.checkout_by"}
    )
    checkin_loans: List["Loan"] = Relationship(
        back_populates="checkin_by_user", sa_relationship_kwargs={"foreign_keys": "Loan.checkin_by"}
    )
    notifications: List["Notification"] = Relationship(back_populates="user")
    audit_logs: List["AuditLog"] = Relationship(back_populates="user")
    training_certificates: List["TrainingCertificate"] = Relationship(back_populates="user")
    headed_labs: List["Lab"] = Relationship(
        back_populates="head", sa_relationship_kwargs={"foreign_keys": "Lab.head_id"}
    )


class Lab(SQLModel, table=True):
    __tablename__ = "labs"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    code: str = Field(unique=True, max_length=20)
    name: str = Field(max_length=100)
    location: str = Field(max_length=200)
    capacity: int = Field(gt=0)
    operating_hours: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    head_id: Optional[str] = Field(default=None, foreign_key="users.id")
    contact_person: str = Field(max_length=100)
    contact_email: str = Field(max_length=255)
    rules_pdf: Optional[str] = Field(default=None, max_length=500)  # File path
    sop_pdf: Optional[str] = Field(default=None, max_length=500)  # File path
    gallery: List[str] = Field(default=[], sa_column=Column(JSON))  # List of image paths
    description: str = Field(default="", max_length=1000)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    head: Optional[User] = Relationship(
        back_populates="headed_labs", sa_relationship_kwargs={"foreign_keys": "Lab.head_id"}
    )
    users: List[User] = Relationship(back_populates="lab")
    equipment: List["Equipment"] = Relationship(back_populates="lab")
    loans: List["Loan"] = Relationship(back_populates="lab")


class Equipment(SQLModel, table=True):
    __tablename__ = "equipment"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    lab_id: str = Field(foreign_key="labs.id")
    code: str = Field(max_length=50)  # Unique per lab
    name: str = Field(max_length=200)
    brand: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    serial_no: Optional[str] = Field(default=None, max_length=100)
    image: Optional[str] = Field(default=None, max_length=500)  # Image file path
    specification: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    manual_pdf: Optional[str] = Field(default=None, max_length=500)  # Manual file path
    status: EquipmentStatus = Field(default=EquipmentStatus.available)
    needs_head_approval: bool = Field(default=False)
    calibration_due_date: Optional[Date] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    lab: Lab = Relationship(back_populates="equipment")
    loans: List["Loan"] = Relationship(back_populates="equipment")
    maintenance_records: List["Maintenance"] = Relationship(back_populates="equipment")
    training_certificates: List["TrainingCertificate"] = Relationship(back_populates="equipment")


class Loan(SQLModel, table=True):
    __tablename__ = "loans"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    equipment_id: str = Field(foreign_key="equipment.id")
    borrower_id: str = Field(foreign_key="users.id")
    supervisor_id: Optional[str] = Field(default=None, foreign_key="users.id")
    lab_id: str = Field(foreign_key="labs.id")  # Denormalized for queries
    start_time: datetime
    end_time: datetime
    purpose: str = Field(max_length=500)
    course: Optional[str] = Field(default=None, max_length=100)
    project: Optional[str] = Field(default=None, max_length=200)
    jsa_pdf: str = Field(max_length=500)  # Mandatory JSA file path
    status: LoanStatus = Field(default=LoanStatus.pending)
    approved_by: Optional[str] = Field(default=None, foreign_key="users.id")
    head_approved_by: Optional[str] = Field(default=None, foreign_key="users.id")
    checkout_by: Optional[str] = Field(default=None, foreign_key="users.id")
    checkin_by: Optional[str] = Field(default=None, foreign_key="users.id")
    checkout_condition: Optional[str] = Field(default=None, max_length=1000)
    checkin_condition: Optional[str] = Field(default=None, max_length=1000)
    photo_before: Optional[str] = Field(default=None, max_length=500)  # Photo file path
    photo_after: Optional[str] = Field(default=None, max_length=500)  # Photo file path
    late_minutes: int = Field(default=0)
    damage_report: Optional[str] = Field(default=None, max_length=1000)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    equipment: Equipment = Relationship(back_populates="loans")
    borrower: User = Relationship(
        back_populates="borrowed_loans", sa_relationship_kwargs={"foreign_keys": "Loan.borrower_id"}
    )
    supervisor: Optional[User] = Relationship(
        back_populates="supervised_loans", sa_relationship_kwargs={"foreign_keys": "Loan.supervisor_id"}
    )
    lab: Lab = Relationship(back_populates="loans")
    approved_by_user: Optional[User] = Relationship(
        back_populates="approved_loans", sa_relationship_kwargs={"foreign_keys": "Loan.approved_by"}
    )
    head_approved_by_user: Optional[User] = Relationship(
        back_populates="head_approved_loans", sa_relationship_kwargs={"foreign_keys": "Loan.head_approved_by"}
    )
    checkout_by_user: Optional[User] = Relationship(
        back_populates="checkout_loans", sa_relationship_kwargs={"foreign_keys": "Loan.checkout_by"}
    )
    checkin_by_user: Optional[User] = Relationship(
        back_populates="checkin_loans", sa_relationship_kwargs={"foreign_keys": "Loan.checkin_by"}
    )


class Maintenance(SQLModel, table=True):
    __tablename__ = "maintenance"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    equipment_id: str = Field(foreign_key="equipment.id")
    type: MaintenanceType
    date: Date
    notes: str = Field(max_length=1000)
    doc_pdf: Optional[str] = Field(default=None, max_length=500)  # Document file path
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    equipment: Equipment = Relationship(back_populates="maintenance_records")


class Notification(SQLModel, table=True):
    __tablename__ = "notifications"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    type: str = Field(max_length=50)
    title: str = Field(max_length=200)
    message: str = Field(max_length=1000)
    payload: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    is_read: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: User = Relationship(back_populates="notifications")


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: Optional[str] = Field(default=None, foreign_key="users.id")
    action: str = Field(max_length=100)
    entity: str = Field(max_length=100)
    entity_id: str = Field(max_length=100)
    detail: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: Optional[User] = Relationship(back_populates="audit_logs")


class Settings(SQLModel, table=True):
    __tablename__ = "settings"  # type: ignore[assignment]

    key: str = Field(primary_key=True, max_length=100)
    value: Dict[str, Any] = Field(sa_column=Column(JSON))


class TrainingCertificate(SQLModel, table=True):
    __tablename__ = "training_certificates"  # type: ignore[assignment]

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    equipment_id: str = Field(foreign_key="equipment.id")
    issued_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = Field(default=None)

    # Relationships
    user: User = Relationship(back_populates="training_certificates")
    equipment: Equipment = Relationship(back_populates="training_certificates")


# Non-persistent schemas (for validation, forms, API requests/responses)
class UserCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    email: str = Field(max_length=255)
    role: UserRole
    npm: Optional[str] = Field(default=None, max_length=20)
    nip: Optional[str] = Field(default=None, max_length=20)
    phone: Optional[str] = Field(default=None, max_length=20)
    lab_id: Optional[str] = Field(default=None)


class UserUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=20)
    is_active: Optional[bool] = Field(default=None)
    is_verified: Optional[bool] = Field(default=None)
    lab_id: Optional[str] = Field(default=None)


class StudentRegister(SQLModel, table=False):
    name: str = Field(max_length=100)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=100)
    npm: str = Field(max_length=20)
    phone: Optional[str] = Field(default=None, max_length=20)


class LoginRequest(SQLModel, table=False):
    email: str = Field(max_length=255)
    password: str = Field(max_length=100)


class PasswordResetRequest(SQLModel, table=False):
    email: str = Field(max_length=255)
    reason: str = Field(max_length=500)


class PasswordResetPerform(SQLModel, table=False):
    token: str
    new_password: str = Field(min_length=8, max_length=100)


class LabCreate(SQLModel, table=False):
    code: str = Field(max_length=20)
    name: str = Field(max_length=100)
    location: str = Field(max_length=200)
    capacity: int = Field(gt=0)
    operating_hours: Dict[str, Any] = Field(default={})
    head_id: Optional[str] = Field(default=None)
    contact_person: str = Field(max_length=100)
    contact_email: str = Field(max_length=255)
    description: str = Field(default="", max_length=1000)


class LabUpdate(SQLModel, table=False):
    code: Optional[str] = Field(default=None, max_length=20)
    name: Optional[str] = Field(default=None, max_length=100)
    location: Optional[str] = Field(default=None, max_length=200)
    capacity: Optional[int] = Field(default=None, gt=0)
    operating_hours: Optional[Dict[str, Any]] = Field(default=None)
    head_id: Optional[str] = Field(default=None)
    contact_person: Optional[str] = Field(default=None, max_length=100)
    contact_email: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)


class EquipmentCreate(SQLModel, table=False):
    lab_id: str
    code: str = Field(max_length=50)
    name: str = Field(max_length=200)
    brand: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    serial_no: Optional[str] = Field(default=None, max_length=100)
    specification: Dict[str, Any] = Field(default={})
    needs_head_approval: bool = Field(default=False)
    calibration_due_date: Optional[Date] = Field(default=None)


class EquipmentUpdate(SQLModel, table=False):
    code: Optional[str] = Field(default=None, max_length=50)
    name: Optional[str] = Field(default=None, max_length=200)
    brand: Optional[str] = Field(default=None, max_length=100)
    model: Optional[str] = Field(default=None, max_length=100)
    serial_no: Optional[str] = Field(default=None, max_length=100)
    specification: Optional[Dict[str, Any]] = Field(default=None)
    status: Optional[EquipmentStatus] = Field(default=None)
    needs_head_approval: Optional[bool] = Field(default=None)
    calibration_due_date: Optional[Date] = Field(default=None)


class LoanCreate(SQLModel, table=False):
    equipment_id: str
    supervisor_id: Optional[str] = Field(default=None)
    start_time: datetime
    end_time: datetime
    purpose: str = Field(max_length=500)
    course: Optional[str] = Field(default=None, max_length=100)
    project: Optional[str] = Field(default=None, max_length=200)


class LoanApproval(SQLModel, table=False):
    approved: bool
    comments: Optional[str] = Field(default=None, max_length=500)


class LoanCheckout(SQLModel, table=False):
    checkout_condition: str = Field(max_length=1000)


class LoanCheckin(SQLModel, table=False):
    checkin_condition: str = Field(max_length=1000)
    damage_report: Optional[str] = Field(default=None, max_length=1000)
    late_minutes: int = Field(default=0, ge=0)


class MaintenanceCreate(SQLModel, table=False):
    equipment_id: str
    type: MaintenanceType
    date: Date
    notes: str = Field(max_length=1000)


class MaintenanceUpdate(SQLModel, table=False):
    type: Optional[MaintenanceType] = Field(default=None)
    date: Optional[Date] = Field(default=None)
    notes: Optional[str] = Field(default=None, max_length=1000)


class NotificationUpdate(SQLModel, table=False):
    is_read: bool


class SettingsUpdate(SQLModel, table=False):
    value: Dict[str, Any]


class TrainingCertificateCreate(SQLModel, table=False):
    user_id: str
    equipment_id: str
    expires_at: Optional[datetime] = Field(default=None)


# Response schemas for API
class UserResponse(SQLModel, table=False):
    id: str
    name: str
    email: str
    role: UserRole
    is_active: bool
    is_verified: bool
    npm: Optional[str]
    nip: Optional[str]
    phone: Optional[str]
    lab_id: Optional[str]
    must_change_password: bool
    created_at: str  # ISO format
    updated_at: str  # ISO format


class LabResponse(SQLModel, table=False):
    id: str
    code: str
    name: str
    location: str
    capacity: int
    operating_hours: Dict[str, Any]
    head_id: Optional[str]
    contact_person: str
    contact_email: str
    description: str
    created_at: str  # ISO format
    updated_at: str  # ISO format


class EquipmentResponse(SQLModel, table=False):
    id: str
    lab_id: str
    code: str
    name: str
    brand: Optional[str]
    model: Optional[str]
    serial_no: Optional[str]
    specification: Dict[str, Any]
    status: EquipmentStatus
    needs_head_approval: bool
    calibration_due_date: Optional[str]  # ISO date format
    created_at: str  # ISO format
    updated_at: str  # ISO format


class LoanResponse(SQLModel, table=False):
    id: str
    equipment_id: str
    borrower_id: str
    supervisor_id: Optional[str]
    lab_id: str
    start_time: str  # ISO format
    end_time: str  # ISO format
    purpose: str
    course: Optional[str]
    project: Optional[str]
    status: LoanStatus
    approved_by: Optional[str]
    head_approved_by: Optional[str]
    checkout_by: Optional[str]
    checkin_by: Optional[str]
    late_minutes: int
    damage_report: Optional[str]
    created_at: str  # ISO format
    updated_at: str  # ISO format


class NotificationResponse(SQLModel, table=False):
    id: str
    user_id: str
    type: str
    title: str
    message: str
    payload: Dict[str, Any]
    is_read: bool
    created_at: str  # ISO format
