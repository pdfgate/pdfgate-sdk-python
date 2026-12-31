"""Response models for PDFGate API results."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional, TypedDict


class DocumentStatus(Enum):
    COMPLETED = "completed"
    PROCESSING = "processing"
    EXPIRED = "expired"
    FAILED = "failed"


class DocumentType(Enum):
    """Document types reported by the PDFGate API."""

    FROM_HTML = "from_html"
    UPLOADED = "uploaded"
    FLATTENED = "flattened"
    WATERMARKED = "watermarked"
    ENCRYPTED = "encrypted"
    COMPRESSED = "compressed"
    SIGNED = "signed"
    SIGNATURE_AUDIT_LOG = "signature_audit_log"
    DOCUMENT_FIELDS_ADDED = "document_fields_added"
    SIGNING_TEMPLATE = "signing_template"


class EnvelopeStatus(Enum):
    DRAFT = "draft"
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    EXPIRED = "expired"
    VOIDED = "voided"


class EnvelopeDocumentStatus(Enum):
    PENDING = "pending"
    EXPIRED = "expired"
    VOIDED = "voided"
    SENT_FOR_SIGNING = "sent_for_signing"
    SIGNING_IN_PROGRESS = "signing_in_progress"
    SIGNING_FAILED = "signing_failed"
    COMPLETED = "completed"


class DocumentRecipientStatus(Enum):
    PENDING = "pending"
    EXPIRED = "expired"
    VOIDED = "voided"
    SIGNED = "signed"


class WebhookStatus(Enum):
    ACTIVE = "active"
    DISABLED = "disabled"


class WebhookEventType(Enum):
    """Events that a webhook can subscribe to."""

    ENVELOPE_SENT = "envelope.sent"
    ENVELOPE_COMPLETED = "envelope.completed"
    ENVELOPE_EXPIRED = "envelope.expired"
    ENVELOPE_VOIDED = "envelope.voided"
    ENVELOPE_DELETED = "envelope.deleted"
    ENVELOPE_RECIPIENT_SIGNED = "envelope.recipient.signed"
    ENVELOPE_RECIPIENT_ACTIVATED = "envelope.recipient.activated"
    ENVELOPE_RECIPIENT_CHANGED = "envelope.recipient.changed"
    """A recipient who had not signed was replaced with another recipient on a document."""
    ENVELOPE_DOCUMENT_COMPLETED = "envelope.document.completed"
    RECIPIENT_SIGNATURE_ENROLLED = "recipient.signature.enrolled"
    """A recipient completed the enrolment of a stored signature (automatic signing)."""
    RECIPIENT_SIGNATURE_REVOKED = "recipient.signature.revoked"
    """An active stored signature was removed from a recipient."""


class StoredSignatureStatus(Enum):
    """State of a recipient's stored signature (automatic signing)."""

    PENDING = "pending"
    """The enrolment link was sent but the recipient has not completed it."""
    ACTIVE = "active"
    """The signature can be applied to documents."""
    REVOKED = "revoked"
    """The signature was removed."""


class SignatureAdoptionMethod(Enum):
    """How a recipient created their stored signature."""

    TYPE_SIGNATURE = "type_signature"
    DRAW_SIGNATURE = "draw_signature"
    UPLOAD_SIGNATURE = "upload_signature"


class DocumentFieldType(Enum):
    SIGNATURE = "signature"
    TEXT = "text"
    NUMBER = "number"
    TEXT_AREA = "textarea"
    DATE = "date"
    TIME = "time"
    DATETIME = "datetime"
    CHECKBOX = "checkbox"
    RADIO_BUTTON = "radio"
    SELECT = "select"


class EnvelopeFieldResponse(TypedDict, total=False):
    """A field within an envelope recipient response."""

    name: str
    type: DocumentFieldType
    value: Any
    checked: bool
    timezone: str
    source: str
    user_value: str
    user_timezone: str


class EnvelopeRecipientResponse(TypedDict, total=False):
    """A recipient within an envelope document response.

    ``activated_at`` is the time it became the recipient's turn to sign.
    Absent until the recipient is activated. ``auto_sign`` tells whether the
    recipient is signed automatically with their stored signature and
    ``send_signed_copy`` whether the recipient is emailed the signed document
    when the document completes.
    """

    recipient_id: str
    email: str
    embedded: bool
    auto_sign: bool
    send_signed_copy: bool
    status: DocumentRecipientStatus
    signing_order: int
    signed_at: str
    viewed_at: str
    activated_at: str
    fields: list[EnvelopeFieldResponse]
    signing_link: str
    preview_link: str
    request_subject: str
    request_note: str


class EnvelopeDocumentResponse(TypedDict, total=False):
    """A document within an envelope response."""

    source_document_id: str
    signed_document_id: str
    audit_log_document_id: str
    recipients: list[EnvelopeRecipientResponse]
    status: EnvelopeDocumentStatus
    completed_at: str


class EnvelopeViewerResponse(TypedDict, total=False):
    """A viewer of an envelope.

    ``preview_link`` is the link to the signed documents and audit logs of
    the envelope. It is present once a document is completed, and replaced by
    a new link each time another document is completed.
    """

    email: str
    name: str
    preview_link: str


class EnvelopeTemplateResponse(TypedDict, total=False):
    """The signing template an envelope was created from.

    ``id`` is the ID of the signing template and ``version`` is the version
    of the signing template when the envelope was created.
    """

    id: str
    version: int


class PDFGateEnvelope(TypedDict, total=False):
    """Typed dictionary representing a PDFGate envelope response.

    ``branding_id`` is the ID of the branding of the envelope, absent when it
    has none. ``request_subject`` and ``request_note`` are the subject and
    the message of the signature request email set on the envelope, with
    their placeholders. ``viewers`` is absent when the envelope has none.
    ``template`` is the signing template the envelope was created from.
    Absent when the envelope was not created from a signing template.
    """

    id: str
    status: EnvelopeStatus
    documents: list[EnvelopeDocumentResponse]
    created_at: str
    expires_at: str
    completed_at: str
    expired_at: str
    voided_at: str
    void_reason: str
    metadata: Optional[dict[str, Any]]
    branding_id: str
    request_subject: str
    request_note: str
    viewers: list[EnvelopeViewerResponse]
    template: EnvelopeTemplateResponse


class PDFGateBranding(TypedDict, total=False):
    """Typed dictionary representing a PDFGate branding.

    A branding is a logo and an optional colour shown in the signing emails,
    on the signing page and in the audit log of an envelope, in place of the
    PDFGate ones. ``logo_url`` is the public address of the logo image,
    ``logo_width`` and ``logo_height`` are its size in pixels and
    ``primary_color`` is the colour of the buttons and links as a hex value,
    absent when none is set.
    """

    id: str
    name: str
    is_default: bool
    logo_url: str
    logo_width: int
    logo_height: int
    primary_color: str
    metadata: Optional[dict[str, Any]]
    created_at: str
    updated_at: str


class BrandingListResponse(TypedDict, total=False):
    """Typed dictionary representing the brandings of an account."""

    brandings: list[PDFGateBranding]


class SigningTemplateFieldOptionResponse(TypedDict, total=False):
    """One choice of a select or radio field of a signing template.

    ``page`` is the page of a radio button, starting from 1.
    """

    label: str
    value: Any
    page: int
    button_value: str


class SigningTemplateFieldResponse(TypedDict, total=False):
    """A field of a signing template.

    Everything after ``required`` is present only when it is set on the
    field. ``required`` tells whether the recipient must fill in the field.
    ``page`` is the page of the document the field is on, starting from 1.
    ``format`` is the date and time format of a date, time or datetime field.
    ``disabled`` tells whether the field is read-only for the recipient.
    ``auto_fill`` tells whether a datetime field is filled in with the date
    and time of signing. ``value`` is the value the field starts with.
    """

    name: str
    type: DocumentFieldType
    required: bool
    page: int
    description: str
    format: str
    max_length: int
    disabled: bool
    auto_fill: bool
    checked: bool
    value: Any
    options: list[SigningTemplateFieldOptionResponse]


class SigningTemplateRoleResponse(TypedDict, total=False):
    """A role of a signing template document, with the fields its recipient
    fills in.

    ``name`` is the ``role`` to send for the recipient who takes this place.
    """

    name: str
    fields: list[SigningTemplateFieldResponse]


class SigningTemplateDocumentResponse(TypedDict, total=False):
    """A document of a signing template.

    ``document_id`` is the ID to send as ``document_id`` when an envelope is
    created from the template. Every role in ``roles`` needs one recipient in
    an envelope created from the template.
    """

    document_id: str
    name: str
    roles: list[SigningTemplateRoleResponse]


class PDFGateSigningTemplate(TypedDict, total=False):
    """Typed dictionary representing a PDFGate signing template.

    A signing template is one or more documents with fillable fields and
    roles, sent for signing more than once. Each envelope created from it
    gets its own copy of the documents. ``version`` is the version of the
    template that the latest envelope was created from. Absent until the
    first envelope is created from the template.
    """

    id: str
    name: str
    version: int
    documents: list[SigningTemplateDocumentResponse]
    metadata: Optional[dict[str, Any]]
    created_at: str
    updated_at: str


class SigningTemplatePagination(TypedDict, total=False):
    """The paging of a list of signing templates."""

    page: int
    limit: int
    total_records: int
    total_pages: int


class SigningTemplateListResponse(TypedDict, total=False):
    """Typed dictionary representing a page of the signing templates of an
    account."""

    signing_templates: list[PDFGateSigningTemplate]
    pagination: SigningTemplatePagination


class RecipientStoredSignature(TypedDict, total=False):
    """Automatic signing: the reusable signature a recipient stored through the
    enrolment link, or the state of the enrolment.

    ``requested_at`` is when the enrolment link was last sent,
    ``adoption_method`` how the recipient created the signature,
    ``enrolled_at`` when the recipient completed the enrolment, ``revoked_at``
    when the signature was removed, ``last_used_at`` when the signature was
    last applied to a document and ``use_count`` how many documents it was
    applied to. ``image`` is the signature as a PNG data URL, returned only by
    ``get_recipient`` while the signature is active.
    """

    status: StoredSignatureStatus
    requested_at: str
    adoption_method: SignatureAdoptionMethod
    enrolled_at: str
    revoked_at: str
    last_used_at: str
    use_count: int
    image: str


class PDFGateRecipient(TypedDict, total=False):
    """Typed dictionary representing a stored PDFGate recipient.

    ``signature`` is the stored signature of the recipient or the state of its
    enrolment (automatic signing). Absent until an enrolment was requested.
    """

    id: str
    email: str
    name: str
    metadata: Optional[dict[str, Any]]
    created_at: str
    updated_at: str
    last_used_at: str
    signature: RecipientStoredSignature


class RecipientListResponse(TypedDict, total=False):
    """Typed dictionary representing a list of stored recipients."""

    recipients: list[PDFGateRecipient]


class EmbedLinkResponse(TypedDict, total=False):
    """Typed dictionary representing an embedded signing link."""

    url: str
    expires_at: str


class PDFGateDocument(TypedDict, total=False):
    """Typed dictionary representing a PDFGate document response."""

    id: str
    status: DocumentStatus
    created_at: datetime
    expires_at: datetime
    type: Optional[DocumentType]
    file_url: Optional[str]
    size: Optional[int]
    metadata: Optional[dict[str, Any]]
    derived_from: Optional[str]


class WebhookResponse(TypedDict, total=False):
    """Typed dictionary representing a PDFGate webhook."""

    id: str
    url: str
    event_types: list[WebhookEventType]
    status: WebhookStatus
    description: Optional[str]
    secret: Optional[str]
    created_at: str
    updated_at: Optional[str]


class WebhookResource(TypedDict):
    kind: str
    id: str


class WebhookEvent(TypedDict, total=False):
    """Typed dictionary representing a PDFGate Webhook Event response."""

    event_id: str
    event: str
    timestamp: str
    resource: WebhookResource
    data: dict[str, Any]
