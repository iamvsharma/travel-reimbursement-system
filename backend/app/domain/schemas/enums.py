from enum import StrEnum

# ==============================================================================
# Enums
# ==============================================================================

class ExpenseCategory(StrEnum):
    FLIGHT = "FLIGHT"
    HOTEL = "HOTEL"
    MEALS = "MEALS"
    TAXI = "TAXI"
    OTHER = "OTHER"
    
class ReceiptUploadStatus(StrEnum):
    UPLOAD_PENDING = "UPLOAD_PENDING"
    UPLOADING = "UPLOADING"
    UPLOAD_COMPLETE = "UPLOAD_COMPLETE"
    UPLOAD_FAILED = "UPLOAD_FAILED"


class ReceiptProcessingStatus(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PROCESSED = "PROCESSED"
    FAILED = "FAILED"


class ReceiptValidationStatus(StrEnum):
    PENDING = "PENDING"
    VALID = "VALID"
    INVALID = "INVALID"


class DecisionType(StrEnum):
    APPROVE = "APPROVE"
    PARTIALLY_APPROVE = "PARTIALLY_APPROVE"
    REJECT = "REJECT"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class ClaimStatus(StrEnum):
    DRAFT= "DRAFT"
    SUBMITTED = "SUBMITTED"
    PROCESSING = "PROCESSING"
    APPROVED = "APPROVED"
    PARTIALLY_APPROVED = "PARTIALLY_APPROVED"
    REJECTED = "REJECTED"
    MANUAL_REVIEW_PENDING = "MANUAL_REVIEW_PENDING"


class ReviewStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    OVERRIDDEN = "OVERRIDDEN"


class AgentStatus(StrEnum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class ConfidenceLevel(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    
class EmployeeGrade(StrEnum):
    INTERN = "INTERN"
    ASSOCIATE = "ASSOCIATE"
    MANAGER = "MANAGER"
    DIRECTOR = "DIRECTOR"
    VP = "VP"
    EXEC = "EXEC"

class EmployeeRole(StrEnum):
    CLAIMANT = "CLAIMANT"
    REVIEWER = "REVIEWER"