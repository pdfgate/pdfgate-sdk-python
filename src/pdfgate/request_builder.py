"""Request construction utilities for PDFGate API calls."""

from dataclasses import asdict, dataclass
from datetime import timedelta
import json as json_module
import mimetypes
from typing import Any, Optional
import httpx
from pdfgate.config import Config
from pdfgate.dict_keys_converter import convert_snake_keys_to_camel, remove_none_values
from pdfgate.errors import PDFGateError
from pdfgate.params import (
    AddFormFieldsParams,
    ChangeEnvelopeRecipientParams,
    CompressPDFParams,
    CreateBrandingParams,
    CreateEmbedLinkParams,
    CreateEnvelopeParams,
    CreateRecipientParams,
    CreateSigningTemplateEnvelopeParams,
    CreateSigningTemplateParams,
    CreateWebhookParams,
    DeleteBrandingParams,
    DeleteDocumentParams,
    DeleteRecipientParams,
    DeleteSigningTemplateParams,
    DeleteWebhookParams,
    ExtractPDFFormDataParams,
    FileParam,
    FlattenPDFParams,
    GeneratePDFParams,
    GetBrandingParams,
    GetDocumentParams,
    GetEnvelopeParams,
    GetRecipientParams,
    GetSigningTemplateParams,
    GetWebhookParams,
    ListRecipientsParams,
    ListSigningTemplatesParams,
    PDFGateParams,
    ProtectPDFParams,
    RemoveRecipientSignatureParams,
    RequestRecipientSignatureParams,
    SendEnvelopeParams,
    UpdateBrandingParams,
    UpdateRecipientParams,
    UpdateSigningTemplateParams,
    VoidEnvelopeParams,
    DeleteEnvelopeParams,
    UploadFileParams,
    WatermarkType,
    WatermarkPDFParams,
)
from pdfgate.url_builder import URLBuilder

FormDataFileParam = tuple[str, bytes, str]


def get_domain_from_api_key(api_key: str) -> str:
    """Return the API domain corresponding to an API key.

    Args:
        api_key:
            API key string that should start with 'live_' or 'test_'.

    Returns:
        The domain (URL) for the API (production or sandbox).

    Raises:
        PDFGateError: If the API key format is invalid.
    """
    if api_key.startswith("live_"):
        return Config.PRODUCTION_API_DOMAIN
    elif api_key.startswith("test_"):
        return Config.SANDBOX_API_DOMAIN
    else:
        raise PDFGateError(
            "Invalid API key format. Expected to start with 'live_' or 'test_'."
        )


def pdfgate_params_to_params_dict(instance: PDFGateParams) -> dict[str, Any]:
    """Convert a params dataclass into a JSON-ready dict."""
    return convert_snake_keys_to_camel(remove_none_values(asdict(instance)))  # type: ignore[return-value]


@dataclass
class PDFGateRequest:
    """Container for an HTTP request and its timeout."""

    request: httpx.Request
    timeout: int = int(
        timedelta(seconds=Config.DEFAULT_TIMEOUT_SECONDS).total_seconds()
    )


class RequestBuilder:
    """Build HTTP requests for PDFGate endpoints."""

    def __init__(self, api_key: str):
        domain = get_domain_from_api_key(api_key)
        self.url_builder = URLBuilder(domain)
        self.api_key = api_key

    def get_headers(self) -> dict[str, str]:
        """Return the authorization header for API calls."""
        return {"Authorization": f"Bearer {self.api_key}"}

    def _get_request(self, url: str, params: dict[str, Any] = {}) -> httpx.Request:
        """Create a GET request with standard headers."""
        return httpx.Request("GET", url=url, headers=self.get_headers(), params=params)

    def _json_post_request(self, url: str, json: dict[str, Any]) -> httpx.Request:
        """Create a JSON POST request with standard headers."""
        return httpx.Request("POST", url=url, headers=self.get_headers(), json=json)

    def _post_request(self, url: str) -> httpx.Request:
        """Create a POST request without a body with standard headers."""
        return httpx.Request("POST", url=url, headers=self.get_headers())

    def _multipart_post_request(
        self, url: str, data: dict[str, Any] = {}, files: dict[str, Any] = {}
    ) -> httpx.Request:
        """Create a multipart POST request with standard headers."""
        return httpx.Request(
            "POST", url=url, headers=self.get_headers(), data=data, files=files
        )

    def _json_patch_request(self, url: str, json: dict[str, Any]) -> httpx.Request:
        """Create a JSON PATCH request with standard headers."""
        return httpx.Request("PATCH", url=url, headers=self.get_headers(), json=json)

    def _multipart_patch_request(
        self, url: str, data: dict[str, Any] = {}, files: dict[str, Any] = {}
    ) -> httpx.Request:
        """Create a multipart PATCH request with standard headers."""
        return httpx.Request(
            "PATCH", url=url, headers=self.get_headers(), data=data, files=files
        )

    def _branding_form_fields(self, params_dict: dict[str, Any]) -> dict[str, str]:
        """Turn the text fields of a branding into multipart form values."""
        fields: dict[str, str] = {}
        for key, value in params_dict.items():
            if isinstance(value, bool):
                fields[key] = "true" if value else "false"
            elif isinstance(value, dict):
                fields[key] = json_module.dumps(value)
            else:
                fields[key] = str(value)
        return fields

    def _delete_request(self, url: str) -> httpx.Request:
        """Create a DELETE request with standard headers."""
        return httpx.Request("DELETE", url=url, headers=self.get_headers())

    def _build_file_param(
        self, file_param: FileParam, key: str
    ) -> dict[str, FormDataFileParam]:
        """Build a file parameter for multipart requests."""
        if file_param.type is None:
            mime_type, _encoding = mimetypes.guess_type(file_param.name)
            mime_type = mime_type or "application/octet-stream"
        else:
            mime_type = file_param.type or "application/octet-stream"

        return {key: (file_param.name, file_param.data, mime_type)}

    def build_get_file(self, document_id: str) -> PDFGateRequest:
        """Build a request to download a document's file content."""
        url = self.url_builder.get_file_url(document_id)
        request = self._get_request(url)

        return PDFGateRequest(request=request)

    def build_get_document(self, params: GetDocumentParams) -> PDFGateRequest:
        """Build a request to fetch a document's metadata."""
        params_dict: dict[str, int] = {}
        if params.pre_signed_url_expires_in is not None:
            params_dict["preSignedUrlExpiresIn"] = params.pre_signed_url_expires_in

        url = self.url_builder.get_document_url(params.document_id)
        request = self._get_request(url, params_dict)

        return PDFGateRequest(request=request)

    def build_generate_pdf(self, params: GeneratePDFParams) -> PDFGateRequest:
        """Build a request to generate a PDF from HTML or URL."""
        url = self.url_builder.generate_pdf_url()
        params_without_nulls = pdfgate_params_to_params_dict(params)
        params_without_nulls["jsonResponse"] = True
        request = self._json_post_request(url, json=params_without_nulls)
        timeout = int(
            timedelta(minutes=Config.GENERATE_PDF_TIMEOUT_MINUTES).total_seconds()
        )

        return PDFGateRequest(request=request, timeout=timeout)

    def build_flatten_pdf(self, params: FlattenPDFParams) -> PDFGateRequest:
        """Build a request to flatten a PDF by document ID."""
        url = self.url_builder.flatten_pdf_url()
        params_without_nulls = pdfgate_params_to_params_dict(params)
        params_without_nulls["jsonResponse"] = True

        request = self._json_post_request(url, json=params_without_nulls)
        timeout = int(
            timedelta(minutes=Config.FLATTEN_PDF_TIMEOUT_MINUTES).total_seconds()
        )

        return PDFGateRequest(request=request, timeout=timeout)

    def build_add_form_fields(self, params: AddFormFieldsParams) -> PDFGateRequest:
        """Build a request to add form fields to a PDF by document ID."""
        url = self.url_builder.add_form_fields_url()
        params_without_nulls = pdfgate_params_to_params_dict(params)
        # ``field_overrides`` is keyed by the user's actual PDF field names, so its
        # top-level keys must be preserved verbatim (only the override options are
        # converted to camelCase).
        if params.field_overrides is not None:
            params_without_nulls["fieldOverrides"] = {
                field_name: convert_snake_keys_to_camel(
                    remove_none_values(asdict(override))
                )
                for field_name, override in params.field_overrides.items()
            }
        params_without_nulls["jsonResponse"] = True

        request = self._json_post_request(url, json=params_without_nulls)
        timeout = int(
            timedelta(minutes=Config.FLATTEN_PDF_TIMEOUT_MINUTES).total_seconds()
        )

        return PDFGateRequest(request=request, timeout=timeout)

    def build_delete_document(self, params: DeleteDocumentParams) -> PDFGateRequest:
        """Build a request to delete a stored document by ID."""
        url = self.url_builder.get_document_url(params.document_id)
        request = self._delete_request(url)

        return PDFGateRequest(request=request)

    def build_extract_pdf_form_data(
        self, params: ExtractPDFFormDataParams
    ) -> PDFGateRequest:
        """Build a request to extract PDF form data."""
        url = self.url_builder.extract_pdf_form_data_url()
        params_dict = {"documentId": params.document_id}
        request = self._json_post_request(url, json=params_dict)

        return PDFGateRequest(request=request)

    def build_protect_pdf(self, params: ProtectPDFParams) -> PDFGateRequest:
        """Build a request to encrypt a PDF by document ID."""
        url = self.url_builder.protect_pdf_url()
        params_without_nulls = pdfgate_params_to_params_dict(params)
        params_without_nulls["jsonResponse"] = True
        request = self._json_post_request(url=url, json=params_without_nulls)
        timeout = int(
            timedelta(minutes=Config.PROTECT_PDF_TIMEOUT_MINUTES).total_seconds()
        )

        return PDFGateRequest(request=request, timeout=timeout)

    def build_compress_pdf(self, params: CompressPDFParams) -> PDFGateRequest:
        """Build a request to compress a PDF by document ID."""
        url = self.url_builder.compress_pdf_url()
        params_without_nulls = pdfgate_params_to_params_dict(params)
        params_without_nulls["jsonResponse"] = True
        request = self._json_post_request(url=url, json=params_without_nulls)
        timeout = int(
            timedelta(minutes=Config.COMPRESS_PDF_TIMEOUT_MINUTES).total_seconds()
        )

        return PDFGateRequest(request=request, timeout=timeout)

    def build_watermark_pdf(self, params: WatermarkPDFParams) -> PDFGateRequest:
        """Build a request to watermark a PDF by document ID."""
        url = self.url_builder.watermark_pdf_url()
        params_dict = pdfgate_params_to_params_dict(params)
        params_dict["jsonResponse"] = True

        files: dict[str, FormDataFileParam] = {}
        if params.type == WatermarkType.IMAGE and params.watermark is not None:
            files.update(
                self._build_file_param(params_dict.pop("watermark"), "watermark")
            )
        # A custom font file (TTF/OTF) may be uploaded to override the built-in font.
        if params.font_file is not None:
            files.update(
                self._build_file_param(params_dict.pop("fontFile"), "fontFile")
            )

        if files:
            request = self._multipart_post_request(
                url=url, data=params_dict, files=files
            )
        else:
            request = self._json_post_request(url=url, json=params_dict)
        timeout = int(
            timedelta(minutes=Config.WATERMARK_PDF_TIMEOUT_MINUTES).total_seconds()
        )

        return PDFGateRequest(request=request, timeout=timeout)

    def build_create_envelope(self, params: CreateEnvelopeParams) -> PDFGateRequest:
        """Build a request to create a signing envelope."""
        url = self.url_builder.envelope_url()
        body = pdfgate_params_to_params_dict(params)
        # ``no_branding`` is not a field of the API: it sends a null
        # ``brandingId``, which asks for no branding. A left-out ``brandingId``
        # takes the default branding of the account.
        body.pop("noBranding", None)
        if params.no_branding:
            body["brandingId"] = None
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_get_envelope(self, params: GetEnvelopeParams) -> PDFGateRequest:
        """Build a request to fetch a signing envelope."""
        url = self.url_builder.get_envelope_url(params.envelope_id)
        request = self._get_request(url=url)
        return PDFGateRequest(request=request)

    def build_send_envelope(self, params: SendEnvelopeParams) -> PDFGateRequest:
        """Build a request to send a signing envelope to its recipients."""
        url = self.url_builder.send_envelope_url(params.envelope_id)
        request = self._json_post_request(url=url, json={})
        return PDFGateRequest(request=request)

    def build_void_envelope(self, params: VoidEnvelopeParams) -> PDFGateRequest:
        """Build a request to void (cancel) a signing envelope."""
        url = self.url_builder.void_envelope_url(params.envelope_id)
        body = {"reason": params.reason} if params.reason else {}
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_delete_envelope(self, params: DeleteEnvelopeParams) -> PDFGateRequest:
        """Build a request to permanently delete an envelope by ID."""
        url = self.url_builder.get_envelope_url(params.envelope_id)
        request = self._delete_request(url)
        return PDFGateRequest(request=request)

    def build_create_embed_link(self, params: CreateEmbedLinkParams) -> PDFGateRequest:
        """Build a request to create an embedded signing link."""
        url = self.url_builder.embed_link_url(params.envelope_id)
        body = {
            "documentId": params.document_id,
            "recipientId": params.recipient_id,
            "returnUrl": params.return_url,
        }
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_change_envelope_recipient(
        self, params: ChangeEnvelopeRecipientParams
    ) -> PDFGateRequest:
        """Build a request to replace an envelope recipient who has not signed."""
        url = self.url_builder.change_envelope_recipient_url(params.envelope_id)
        body: dict[str, Any] = {"recipientId": params.recipient_id}
        if params.document_ids is not None:
            body["documentIds"] = params.document_ids
        body["newRecipientId"] = params.new_recipient_id
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_create_branding(self, params: CreateBrandingParams) -> PDFGateRequest:
        """Build a multipart request to create a branding."""
        url = self.url_builder.branding_url()
        params_dict = pdfgate_params_to_params_dict(params)
        logo_file_param = self._build_file_param(params_dict.pop("logo"), "logo")
        request = self._multipart_post_request(
            url=url,
            data=self._branding_form_fields(params_dict),
            files=logo_file_param,
        )
        return PDFGateRequest(request=request)

    def build_list_brandings(self) -> PDFGateRequest:
        """Build a request to list the brandings of the account."""
        url = self.url_builder.list_brandings_url()
        request = self._get_request(url=url)
        return PDFGateRequest(request=request)

    def build_get_branding(self, params: GetBrandingParams) -> PDFGateRequest:
        """Build a request to fetch a branding by ID."""
        url = self.url_builder.get_branding_url(params.branding_id)
        request = self._get_request(url=url)
        return PDFGateRequest(request=request)

    def build_update_branding(self, params: UpdateBrandingParams) -> PDFGateRequest:
        """Build a request to update a branding.

        With a new logo the request is multipart, otherwise JSON. An empty
        ``primary_color`` is sent as it is and removes the colour.
        """
        url = self.url_builder.get_branding_url(params.branding_id)
        body = pdfgate_params_to_params_dict(params)
        body.pop("brandingId", None)
        if params.logo is not None:
            logo_file_param = self._build_file_param(body.pop("logo"), "logo")
            request = self._multipart_patch_request(
                url=url,
                data=self._branding_form_fields(body),
                files=logo_file_param,
            )
        else:
            request = self._json_patch_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_delete_branding(self, params: DeleteBrandingParams) -> PDFGateRequest:
        """Build a request to delete a branding by ID."""
        url = self.url_builder.get_branding_url(params.branding_id)
        request = self._delete_request(url)
        return PDFGateRequest(request=request)

    def build_create_signing_template(
        self, params: CreateSigningTemplateParams
    ) -> PDFGateRequest:
        """Build a request to create a signing template."""
        url = self.url_builder.signing_template_url()
        body = pdfgate_params_to_params_dict(params)
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_list_signing_templates(
        self, params: Optional[ListSigningTemplatesParams] = None
    ) -> PDFGateRequest:
        """Build a request to list the signing templates of the account."""
        params_dict: dict[str, int] = {}
        if params is not None and params.page is not None:
            params_dict["page"] = params.page
        if params is not None and params.limit is not None:
            params_dict["limit"] = params.limit

        url = self.url_builder.list_signing_templates_url()
        request = self._get_request(url, params_dict)
        return PDFGateRequest(request=request)

    def build_get_signing_template(
        self, params: GetSigningTemplateParams
    ) -> PDFGateRequest:
        """Build a request to fetch a signing template by ID."""
        url = self.url_builder.get_signing_template_url(params.signing_template_id)
        request = self._get_request(url=url)
        return PDFGateRequest(request=request)

    def build_update_signing_template(
        self, params: UpdateSigningTemplateParams
    ) -> PDFGateRequest:
        """Build a request to update a signing template."""
        url = self.url_builder.get_signing_template_url(params.signing_template_id)
        body = pdfgate_params_to_params_dict(params)
        body.pop("signingTemplateId", None)
        request = self._json_patch_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_delete_signing_template(
        self, params: DeleteSigningTemplateParams
    ) -> PDFGateRequest:
        """Build a request to delete a signing template by ID."""
        url = self.url_builder.get_signing_template_url(params.signing_template_id)
        request = self._delete_request(url)
        return PDFGateRequest(request=request)

    def build_create_signing_template_envelope(
        self, params: CreateSigningTemplateEnvelopeParams
    ) -> PDFGateRequest:
        """Build a request to create an envelope from a signing template."""
        url = self.url_builder.signing_template_envelope_url(params.signing_template_id)
        body = pdfgate_params_to_params_dict(params)
        body.pop("signingTemplateId", None)
        # ``no_branding`` is not a field of the API: it sends a null
        # ``brandingId``, which asks for no branding. A left-out ``brandingId``
        # takes the default branding of the account.
        body.pop("noBranding", None)
        if params.no_branding:
            body["brandingId"] = None
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_create_recipient(self, params: CreateRecipientParams) -> PDFGateRequest:
        """Build a request to store a recipient."""
        url = self.url_builder.recipient_url()
        body = pdfgate_params_to_params_dict(params)
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_list_recipients(self, params: ListRecipientsParams) -> PDFGateRequest:
        """Build a request to list stored recipients by email."""
        url = self.url_builder.list_recipients_url()
        request = self._get_request(url, {"email": params.email})
        return PDFGateRequest(request=request)

    def build_get_recipient(self, params: GetRecipientParams) -> PDFGateRequest:
        """Build a request to fetch a stored recipient by ID."""
        url = self.url_builder.get_recipient_url(params.recipient_id)
        request = self._get_request(url=url)
        return PDFGateRequest(request=request)

    def build_update_recipient(self, params: UpdateRecipientParams) -> PDFGateRequest:
        """Build a request to update a stored recipient's name or metadata."""
        url = self.url_builder.get_recipient_url(params.recipient_id)
        body = pdfgate_params_to_params_dict(params)
        body.pop("recipientId", None)
        request = self._json_patch_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_delete_recipient(self, params: DeleteRecipientParams) -> PDFGateRequest:
        """Build a request to delete a stored recipient by ID."""
        url = self.url_builder.get_recipient_url(params.recipient_id)
        request = self._delete_request(url)
        return PDFGateRequest(request=request)

    def build_request_recipient_signature(
        self, params: RequestRecipientSignatureParams
    ) -> PDFGateRequest:
        """Build a request to email a recipient a signature enrolment link."""
        url = self.url_builder.recipient_signature_request_url(params.recipient_id)
        request = self._post_request(url)
        return PDFGateRequest(request=request)

    def build_remove_recipient_signature(
        self, params: RemoveRecipientSignatureParams
    ) -> PDFGateRequest:
        """Build a request to remove a recipient's stored signature."""
        url = self.url_builder.recipient_signature_url(params.recipient_id)
        request = self._delete_request(url)
        return PDFGateRequest(request=request)

    def build_create_webhook(self, params: CreateWebhookParams) -> PDFGateRequest:
        """Build a request to register a webhook endpoint."""
        url = self.url_builder.webhook_url()
        body = pdfgate_params_to_params_dict(params)
        request = self._json_post_request(url=url, json=body)
        return PDFGateRequest(request=request)

    def build_get_webhook(self, params: GetWebhookParams) -> PDFGateRequest:
        """Build a request to fetch a webhook by ID."""
        url = self.url_builder.get_webhook_url(params.webhook_id)
        request = self._get_request(url=url)
        return PDFGateRequest(request=request)

    def build_delete_webhook(self, params: DeleteWebhookParams) -> PDFGateRequest:
        """Build a request to delete a webhook by ID."""
        url = self.url_builder.get_webhook_url(params.webhook_id)
        request = self._delete_request(url)
        return PDFGateRequest(request=request)

    def build_upload_file(self, params: UploadFileParams) -> PDFGateRequest:
        """Build a request to upload a PDF file to the PDFGate storage"""
        url = self.url_builder.upload_file_url()
        params_dict = pdfgate_params_to_params_dict(params)
        if params.file:
            upload_file_param = self._build_file_param(params_dict.pop("file"), "file")
            request = self._multipart_post_request(
                url=url, data=params_dict, files=upload_file_param
            )
        else:
            request = self._json_post_request(url=url, json=params_dict)

        return PDFGateRequest(request=request)
