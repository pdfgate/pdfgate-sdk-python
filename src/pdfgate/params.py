"""Parameter types and enums used by PDFGate API calls."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, NamedTuple, Optional

from .responses import DocumentFieldType, WebhookEventType


class PageSizeType(Enum):
    """Supported page sizes for generated PDFs."""

    A0 = "a0"
    A1 = "a1"
    A2 = "a2"
    A3 = "a3"
    A4 = "a4"
    A5 = "a5"
    A6 = "a6"
    LEDGER = "ledger"
    TABLOID = "tabloid"
    LEGAL = "legal"
    LETTER = "letter"


class FileOrientation(Enum):
    """Orientation options for generated PDFs."""

    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"


class EmulateMediaType(Enum):
    """Media types for CSS emulation during rendering."""

    SCREEN = "screen"
    PRINT = "print"


class PdfStandardFont(Enum):
    """Standard built-in fonts supported by the renderer."""

    TIMES_ROMAN = "times-roman"
    TIMES_BOLD = "times-bold"
    TIMES_ITALIC = "times-italic"
    TIMES_BOLD_ITALIC = "times-bolditalic"
    HELVETICA = "helvetica"
    HELVETICA_BOLD = "helvetica-bold"
    HELVETICA_OBLIQUE = "helvetica-oblique"
    HELVETICA_BOLD_OBLIQUE = "helvetica-boldoblique"
    COURIER = "courier"
    COURIER_BOLD = "courier-bold"
    COURIER_OBLIQUE = "courier-oblique"
    COURIER_BOLD_OBLIQUE = "courier-boldoblique"


@dataclass
class PdfPageMargin:
    """Margins to apply to a PDF page."""

    top: Optional[str] = None
    bottom: Optional[str] = None
    left: Optional[str] = None
    right: Optional[str] = None


@dataclass
class ClickSelectorChain:
    """Sequence of selectors to click in order."""

    selectors: list[str]


@dataclass
class ClickSelectorChainSetup:
    """Configuration for click selector chains."""

    ignore_failing_chains: Optional[bool] = None
    chains: Optional[list["ClickSelectorChain"]] = None


class FileParam(NamedTuple):
    """Binary file payload for multipart uploads."""

    name: str
    data: bytes
    type: Optional[str] = None

    @classmethod
    def pdf(cls, name: str, data: bytes) -> "FileParam":
        return cls(name=name, data=data, type="application/pdf")


@dataclass
class PDFGateParams:
    """Marker base class for all parameter dataclasses."""

    pass


@dataclass
class GetDocumentParams(PDFGateParams):
    """Parameters for fetching a document's metadata."""

    document_id: str
    pre_signed_url_expires_in: Optional[int] = None


@dataclass
class GetFileParams(PDFGateParams):
    """Parameters for downloading a document's file content."""

    document_id: str


@dataclass
class GetEnvelopeParams(PDFGateParams):
    """Parameters for fetching an envelope's current state."""

    envelope_id: str


@dataclass
class UploadFileParams(PDFGateParams):
    """Parameters for uploading a raw PDF file to PDFGate"""

    file: Optional[FileParam] = None
    url: Optional[str] = None
    metadata: Optional[Any] = None
    pre_signed_url_expires_in: Optional[int] = None


@dataclass
class GeneratePDFAuthentication:
    """ "Authentication credentials for accessing protected web content."""

    username: str
    password: str


@dataclass
class Viewport:
    """Viewport dimensions for rendering."""

    width: int
    height: int


@dataclass
class GeneratePDFParams(PDFGateParams):
    """Parameters for generating a PDF from HTML or a URL."""

    html: Optional[str] = None
    url: Optional[str] = None
    pre_signed_url_expires_in: Optional[int] = None
    page_size_type: Optional[PageSizeType] = None
    width: Optional[int] = None
    height: Optional[int] = None
    orientation: Optional[FileOrientation] = None
    header: Optional[str] = None
    footer: Optional[str] = None
    margin: Optional[PdfPageMargin] = None
    timeout: Optional[int] = None
    javascript: Optional[str] = None
    css: Optional[str] = None
    emulate_media_type: Optional[EmulateMediaType] = None
    http_headers: Optional[dict[str, str]] = None
    metadata: Optional[Any] = None
    wait_for_selector: Optional[str] = None
    click_selector: Optional[str] = None
    click_selector_chain_setup: Optional[ClickSelectorChainSetup] = None
    wait_for_network_idle: Optional[bool] = None
    enable_form_fields: Optional[bool] = None
    delay: Optional[int] = None
    load_images: Optional[bool] = None
    scale: Optional[float] = None
    page_ranges: Optional[str] = None
    print_background: Optional[bool] = None
    user_agent: Optional[str] = None
    authentication: Optional[GeneratePDFAuthentication] = None
    viewport: Optional[Viewport] = None


@dataclass
class FlattenPDFParams(PDFGateParams):
    """Parameters for flattening a PDF by document ID."""

    document_id: Optional[str] = None
    field_names: Optional[list[str]] = None
    pre_signed_url_expires_in: Optional[int] = None
    metadata: Optional[Any] = None


@dataclass
class FieldOverride:
    """Overrides applied to a placeholder field detected in the PDF."""

    options: Optional[list[str]] = None
    height: Optional[int] = None
    width: Optional[int] = None
    role: Optional[str] = None
    font_size: Optional[int] = None
    auto_fill: Optional[bool] = None
    optional: Optional[bool] = None
    description: Optional[str] = None


@dataclass
class ManualFormField:
    """A form field placed at an explicit position on a given page."""

    name: str
    type: DocumentFieldType
    page: int
    height: int
    width: int
    x: float
    y: float
    value: Optional[str] = None
    options: Optional[list[str]] = None
    role: Optional[str] = None
    font_size: Optional[int] = None
    auto_fill: Optional[bool] = None
    optional: Optional[bool] = None
    description: Optional[str] = None


@dataclass
class AddFormFieldsParams(PDFGateParams):
    """Parameters for adding interactive form fields to a PDF by document ID."""

    document_id: Optional[str] = None
    field_overrides: Optional[dict[str, FieldOverride]] = None
    fields: Optional[list[ManualFormField]] = None
    pre_signed_url_expires_in: Optional[int] = None
    metadata: Optional[Any] = None


@dataclass
class DeleteDocumentParams(PDFGateParams):
    """Parameters for deleting a stored document by ID."""

    document_id: str


@dataclass
class ExtractPDFFormDataParams(PDFGateParams):
    """Parameters for extracting form data by document ID."""

    document_id: str


class EncryptionAlgorithm(Enum):
    """Supported encryption algorithms."""

    AES_256 = "AES256"
    AES_128 = "AES128"


@dataclass
class ProtectPDFParams(PDFGateParams):
    """Parameters for protecting a PDF by document ID."""

    document_id: Optional[str] = None
    algorithm: Optional[EncryptionAlgorithm] = None
    user_password: Optional[str] = None
    owner_password: Optional[str] = None
    disable_print: Optional[bool] = None
    disable_copy: Optional[bool] = None
    disable_editing: Optional[bool] = None
    encrypt_metadata: Optional[bool] = None
    pre_signed_url_expires_in: Optional[int] = None
    metadata: Optional[Any] = None


@dataclass
class CompressPDFParams(PDFGateParams):
    """Parameters for compressing a PDF by document ID."""

    document_id: Optional[str] = None
    linearize: Optional[bool] = None
    pre_signed_url_expires_in: Optional[int] = None
    metadata: Optional[Any] = None


class WatermarkType(Enum):
    TEXT = "text"
    IMAGE = "image"


@dataclass
class EnvelopeRecipient(PDFGateParams):
    """A recipient on a document within an envelope.

    Provide either ``email`` and ``name`` or the ``recipient_id`` of a stored
    recipient, never both. Recipients marked ``embedded`` sign inside your own
    application through an embed link and receive no emails from PDFGate.

    ``signing_order`` is the signing order of the recipient, starting from 1.
    Recipients sign one after another in this order and a recipient is
    activated once everyone with a lower value has signed. Recipients with the
    same value can sign in parallel. Provide it for every recipient of a
    document or for none. Omitted, all recipients can sign immediately.

    ``auto_sign`` enables automatic signing: the stored signature of the
    referenced recipient is applied on their behalf when their turn to sign
    comes, with no signing session or email. Requires ``recipient_id``
    pointing to a recipient with an active stored signature and cannot be
    combined with ``embedded``. Every required field of the recipient must
    already have a value before the document is sent, except signature and
    auto-filled date fields.

    ``send_signed_copy`` controls whether this recipient is emailed the signed
    document when the document completes. Defaults to ``True`` for recipients
    who sign through the emailed signing link and ``False`` for embedded and
    automatic signing recipients.

    ``request_subject`` and ``request_note`` are the subject and the message
    of the signature request email for this recipient only. The subject is
    one line of up to 200 characters and the message is plain text of up to
    2,000 characters. They override the envelope's ``request_subject`` and
    ``request_note`` and the default subject and text.
    """

    email: Optional[str] = None
    name: Optional[str] = None
    recipient_id: Optional[str] = None
    role: Optional[str] = None
    reminder_interval_days: Optional[int] = None
    reminder_attempts: Optional[int] = None
    embedded: Optional[bool] = None
    signing_order: Optional[int] = None
    auto_sign: Optional[bool] = None
    send_signed_copy: Optional[bool] = None
    request_subject: Optional[str] = None
    request_note: Optional[str] = None


@dataclass
class EnvelopeViewer(PDFGateParams):
    """A person who does not sign and receives the signed documents by email.

    The ``email`` cannot be the email of a recipient of the envelope.
    """

    email: str
    name: str


@dataclass
class EnvelopeDocument(PDFGateParams):
    """A document to include in an envelope."""

    source_document_id: str
    name: str
    recipients: list["EnvelopeRecipient"]


@dataclass
class CreateEnvelopeParams(PDFGateParams):
    """Parameters for creating a signing envelope.

    ``expires_in_days`` controls how many days until the envelope and its
    signing links expire, counted from creation (min 1, max 90). Defaults to
    the account's envelope expiration setting.

    ``branding_id`` is the ID of the branding shown in the signing emails, on
    the signing page and in the audit log. When omitted, the default branding
    of the account is used. Set ``no_branding`` to ``True`` to use no
    branding; it wins over ``branding_id``.

    ``request_subject`` is the subject of the signature request email, on one
    line and up to 200 characters. ``request_note`` is its message, as plain
    text of up to 2,000 characters; line breaks are kept and it replaces the
    default text of the email. The placeholders ``{{documentName}}``,
    ``{{recipientName}}`` and ``{{requesterName}}`` are replaced when the
    email is sent.

    ``viewers`` are up to 10 people who do not sign and receive the signed
    documents by email. Viewers cannot be changed after the envelope is
    created.
    """

    documents: list["EnvelopeDocument"]
    requester_name: str
    metadata: Optional[dict] = None
    expires_in_days: Optional[int] = None
    branding_id: Optional[str] = None
    no_branding: bool = False
    request_subject: Optional[str] = None
    request_note: Optional[str] = None
    viewers: Optional[list["EnvelopeViewer"]] = None


@dataclass
class SendEnvelopeParams(PDFGateParams):
    """Parameters for sending a signing envelope to its recipients."""

    envelope_id: str


@dataclass
class VoidEnvelopeParams(PDFGateParams):
    """Parameters for voiding (cancelling) a signing envelope.

    The optional ``reason`` (max 500 characters) is visible to recipients: it
    is included in the cancellation email sent to recipients who had not
    signed yet.
    """

    envelope_id: str
    reason: Optional[str] = None


@dataclass
class DeleteEnvelopeParams(PDFGateParams):
    """Parameters for permanently deleting an envelope."""

    envelope_id: str


@dataclass
class CreateEmbedLinkParams(PDFGateParams):
    """Parameters for creating an embedded signing link.

    ``document_id`` is the envelope document ID (``source_document_id``),
    ``recipient_id`` is the recipient ID of the embedded recipient, and
    ``return_url`` is the URL the signing session redirects to when it ends.
    """

    envelope_id: str
    document_id: str
    recipient_id: str
    return_url: str


@dataclass
class ChangeEnvelopeRecipientParams(PDFGateParams):
    """Parameters for replacing an envelope recipient who has not signed.

    ``envelope_id`` is the envelope ID. The envelope must be in ``created`` or
    ``in_progress`` status. ``recipient_id`` is the ID of the recipient to
    replace, as returned in the envelope's recipients. ``new_recipient_id`` is
    the ID of the recipient who takes the place and must be different from
    ``recipient_id``.

    ``document_ids`` is the ``source_document_id`` of each envelope document
    to change the recipient on. When omitted, every document the recipient has
    not signed is changed.
    """

    envelope_id: str
    recipient_id: str
    new_recipient_id: str
    document_ids: Optional[list[str]] = None


@dataclass
class CreateBrandingParams(PDFGateParams):
    """Parameters for creating a branding.

    ``name`` is the name of the branding, up to 100 characters. ``logo`` is
    the logo image, as a PNG or JPG file of 200 KB or less; its width and its
    height can be up to 2000 pixels each. ``primary_color`` is the colour of
    the buttons and links, as a hex value such as ``#0055d4``, and must be
    dark enough for white text. ``is_default`` makes this the default
    branding of the account, in place of the previous one.
    """

    name: str
    logo: FileParam
    primary_color: Optional[str] = None
    is_default: Optional[bool] = None
    metadata: Optional[dict] = None


@dataclass
class GetBrandingParams(PDFGateParams):
    """Parameters for fetching a branding by ID."""

    branding_id: str


@dataclass
class UpdateBrandingParams(PDFGateParams):
    """Parameters for updating a branding. Only the fields you set change.

    ``logo`` is a new logo image, as a PNG or JPG file. The earlier
    ``logo_url`` keeps working; its ending follows the file type, so it
    changes when a PNG is replaced with a JPG. ``primary_color`` is a new
    colour as a hex value such as ``#0055d4``; an empty string removes the
    colour.
    ``is_default`` set to ``True`` makes this the default branding and
    ``False`` removes the mark from it. ``metadata`` replaces the stored
    metadata as a whole.
    """

    branding_id: str
    name: Optional[str] = None
    logo: Optional[FileParam] = None
    primary_color: Optional[str] = None
    is_default: Optional[bool] = None
    metadata: Optional[dict] = None


@dataclass
class DeleteBrandingParams(PDFGateParams):
    """Parameters for deleting a branding by ID."""

    branding_id: str


@dataclass
class SigningTemplateDocument(PDFGateParams):
    """A stored document that a signing template takes a copy of.

    ``source_document_id`` is the ID of a stored document with fillable
    fields. The template gets its own copy of the document and of its fields.
    ``name`` is the name of the document inside the signing template and its
    envelopes.
    """

    source_document_id: str
    name: str


@dataclass
class CreateSigningTemplateParams(PDFGateParams):
    """Parameters for creating a signing template.

    ``name`` is the name of the signing template. ``documents`` are the stored
    documents to copy into the template, each with a ``source_document_id``
    and a ``name``.
    """

    name: str
    documents: list["SigningTemplateDocument"]
    metadata: Optional[dict] = None


@dataclass
class ListSigningTemplatesParams(PDFGateParams):
    """Parameters for listing the signing templates of the account.

    ``page`` is the page to return, starting from 1. Defaults to 1. ``limit``
    is the number of signing templates per page, from 1 to 100. Defaults to
    20.
    """

    page: Optional[int] = None
    limit: Optional[int] = None


@dataclass
class GetSigningTemplateParams(PDFGateParams):
    """Parameters for fetching a signing template by ID."""

    signing_template_id: str


@dataclass
class UpdateSigningTemplateParams(PDFGateParams):
    """Parameters for updating a signing template. Only the fields you set
    change, and at least one of ``name``, ``metadata`` and ``documents`` is
    needed.

    ``metadata`` replaces the stored metadata as a whole. ``documents``
    replaces every document of the template with new copies. Each new document
    gets a new ``document_id``.
    """

    signing_template_id: str
    name: Optional[str] = None
    metadata: Optional[dict] = None
    documents: Optional[list["SigningTemplateDocument"]] = None


@dataclass
class DeleteSigningTemplateParams(PDFGateParams):
    """Parameters for deleting a signing template by ID."""

    signing_template_id: str


@dataclass
class SigningTemplateEnvelopeRecipient(PDFGateParams):
    """A recipient of an envelope created from a signing template.

    ``role`` is the role of the template document that this recipient takes.
    The other fields are the ones of ``EnvelopeRecipient``.
    """

    role: str
    email: Optional[str] = None
    name: Optional[str] = None
    recipient_id: Optional[str] = None
    reminder_interval_days: Optional[int] = None
    reminder_attempts: Optional[int] = None
    embedded: Optional[bool] = None
    signing_order: Optional[int] = None
    auto_sign: Optional[bool] = None
    send_signed_copy: Optional[bool] = None
    request_subject: Optional[str] = None
    request_note: Optional[str] = None


@dataclass
class SigningTemplateEnvelopeDocument(PDFGateParams):
    """A document of an envelope created from a signing template.

    ``document_id`` is the ``document_id`` of the document in the signing
    template. ``recipients`` holds one recipient for each role of the template
    document. ``name`` is the name of the document in the envelope. Defaults
    to its name in the template.
    """

    document_id: str
    recipients: list["SigningTemplateEnvelopeRecipient"]
    name: Optional[str] = None


@dataclass
class CreateSigningTemplateEnvelopeParams(PDFGateParams):
    """Parameters for creating an envelope from a signing template.

    The parameters of ``CreateEnvelopeParams``, with the documents named by
    the ``document_id`` they have in the signing template.
    ``signing_template_id`` is the signing template ID. ``documents`` holds
    every document of the signing template, each one once.
    """

    signing_template_id: str
    documents: list["SigningTemplateEnvelopeDocument"]
    requester_name: str
    metadata: Optional[dict] = None
    expires_in_days: Optional[int] = None
    branding_id: Optional[str] = None
    no_branding: bool = False
    request_subject: Optional[str] = None
    request_note: Optional[str] = None
    viewers: Optional[list["EnvelopeViewer"]] = None


@dataclass
class CreateRecipientParams(PDFGateParams):
    """Parameters for storing a recipient in your account.

    The ``email`` is stored lowercased and cannot be changed later. Emails are
    not unique; every call creates a new recipient.
    """

    email: str
    name: Optional[str] = None
    metadata: Optional[dict] = None


@dataclass
class ListRecipientsParams(PDFGateParams):
    """Parameters for listing stored recipients by email (case-insensitive)."""

    email: str


@dataclass
class GetRecipientParams(PDFGateParams):
    """Parameters for fetching a stored recipient by ID."""

    recipient_id: str


@dataclass
class UpdateRecipientParams(PDFGateParams):
    """Parameters for updating a stored recipient's name or metadata.

    The email cannot be changed.
    """

    recipient_id: str
    name: Optional[str] = None
    metadata: Optional[dict] = None


@dataclass
class DeleteRecipientParams(PDFGateParams):
    """Parameters for deleting a stored recipient by ID."""

    recipient_id: str


@dataclass
class RequestRecipientSignatureParams(PDFGateParams):
    """Parameters for emailing a recipient the link to store a reusable
    signature (automatic signing)."""

    recipient_id: str


@dataclass
class RemoveRecipientSignatureParams(PDFGateParams):
    """Parameters for removing a recipient's stored signature or cancelling a
    pending enrolment (automatic signing)."""

    recipient_id: str


@dataclass
class WatermarkPDFParams(PDFGateParams):
    """Parameters for watermarking a PDF by document ID."""

    type: WatermarkType
    document_id: Optional[str] = None
    text: Optional[str] = None
    watermark: Optional[FileParam] = None
    font: Optional[PdfStandardFont] = None
    font_file: Optional[FileParam] = None
    font_size: Optional[int] = None
    font_color: Optional[str] = None
    opacity: Optional[float] = None
    x_position: Optional[int] = None
    y_position: Optional[int] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    rotate: Optional[float] = None
    pre_signed_url_expires_in: Optional[int] = None
    metadata: Optional[Any] = None


@dataclass
class CreateWebhookParams(PDFGateParams):
    """Parameters for registering a webhook endpoint."""

    url: str
    event_types: list[WebhookEventType]
    description: Optional[str] = None


@dataclass
class GetWebhookParams(PDFGateParams):
    """Parameters for fetching a webhook by ID."""

    webhook_id: str


@dataclass
class DeleteWebhookParams(PDFGateParams):
    """Parameters for deleting a webhook by ID."""

    webhook_id: str
