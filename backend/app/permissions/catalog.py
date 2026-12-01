import uuid

ROLE_IDS = {
    "LAB_HEAD": uuid.UUID("11111111-1111-4111-8111-111111111111"),
    "LAB_ADMIN": uuid.UUID("22222222-2222-4222-8222-222222222222"),
    "PROJECT_LEAD": uuid.UUID("33333333-3333-4333-8333-333333333333"),
    "PROJECT_COORDINATOR": uuid.UUID("44444444-4444-4444-8444-444444444444"),
}

ROLE_NAMES = {
    "LAB_HEAD": "Laboratory Head",
    "LAB_ADMIN": "Laboratory Admin",
    "PROJECT_LEAD": "Project Lead",
    "PROJECT_COORDINATOR": "Project Coordinator",
}

# code, description, module
PERMISSIONS: list[tuple[str, str, str]] = [
    ("inventory.read", "View laboratory inventory", "inventory"),
    ("inventory.manage", "Create and edit chemical masters", "inventory"),
    ("stock.purchase", "Record purchases", "inventory"),
    ("stock.adjust", "Record stock adjustments", "inventory"),
    ("sds.manage", "Upload and replace SDS documents", "sds"),
    ("sds.read", "View SDS documents in scope", "sds"),
    ("projects.manage", "Create projects and assign members", "projects"),
    ("projects.read_own", "View assigned projects", "projects"),
    ("users.manage_admins", "Manage Laboratory Admin accounts", "users"),
    ("users.manage_project_staff", "Manage project leads and coordinators", "users"),
    ("catalogue.search", "Search the chemical catalogue", "inventory"),
    ("requisitions.submit", "Submit chemical requisitions", "requisitions"),
    ("requisitions.review", "Approve, reject, or clarify requisitions", "requisitions"),
    ("allocations.manage", "Allocate chemical batches", "allocations"),
    ("distributions.manage", "Distribute allocated chemicals to coordinators", "allocations"),
    ("consumption.record", "Record chemical consumption", "consumption"),
    ("returns.request", "Request a chemical return", "returns"),
    ("returns.verify", "Verify a chemical return", "returns"),
    ("reports.organization", "View organization-wide analytics", "reports"),
    ("reports.laboratory", "View laboratory operational reports", "reports"),
    ("reports.project", "View project reports", "reports"),
    ("reports.own_usage", "View own usage history", "reports"),
    ("qr.scan", "Scan a chemical batch QR code", "inventory"),
    ("notifications.read", "Read own notifications", "notifications"),
    ("audit.read", "Read the audit log", "audit"),
]

_HEAD = [
    "inventory.read",
    "inventory.manage",
    "stock.purchase",
    "stock.adjust",
    "sds.manage",
    "sds.read",
    "projects.manage",
    "projects.read_own",
    "users.manage_admins",
    "users.manage_project_staff",
    "catalogue.search",
    "requisitions.review",
    "allocations.manage",
    "returns.verify",
    "reports.organization",
    "reports.laboratory",
    "reports.project",
    "qr.scan",
    "notifications.read",
    "audit.read",
]

_ADMIN = [
    code
    for code in _HEAD
    if code not in {"users.manage_admins", "reports.organization", "audit.read"}
]

ROLE_GRANTS: dict[str, list[str]] = {
    "LAB_HEAD": _HEAD,
    "LAB_ADMIN": _ADMIN,
    "PROJECT_LEAD": [
        "projects.read_own",
        "catalogue.search",
        "requisitions.submit",
        "distributions.manage",
        "returns.request",
        "reports.project",
        "sds.read",
        "qr.scan",
        "notifications.read",
    ],
    "PROJECT_COORDINATOR": [
        "projects.read_own",
        "consumption.record",
        "returns.request",
        "reports.own_usage",
        "sds.read",
        "qr.scan",
        "notifications.read",
    ],
}


def permission_id(code: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, f"chemstock:permission:{code}")
