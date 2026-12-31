from typing import Any, Optional

from pdfgate.http_client import PDFGateHTTPClientAsync, PDFGateHTTPClientSync
from pdfgate.request_builder import RequestBuilder, get_domain_from_api_key
from pdfgate.response_builder import ResponseBuilder

from .errors import ParamsValidationError
from .params import (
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
    FlattenPDFParams,
    GeneratePDFParams,
    GetBrandingParams,
    GetDocumentParams,
    GetEnvelopeParams,
    GetFileParams,
    GetRecipientParams,
    GetSigningTemplateParams,
    GetWebhookParams,
    ListRecipientsParams,
    ListSigningTemplatesParams,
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
    WatermarkPDFParams,
)
from .responses import (
    BrandingListResponse,
    EmbedLinkResponse,
    PDFGateBranding,
    PDFGateDocument,
    PDFGateEnvelope,
    PDFGateRecipient,
    PDFGateSigningTemplate,
    RecipientListResponse,
    SigningTemplateListResponse,
    WebhookResponse,
)


class PDFGate:
    """Client for the PDFGate API.

    Attributes:
        api_key (str):
            API key used for authentication.
        domain (str):
            Base API domain derived from the API key.
        request_builder (RequestBuilder):
            Builds HTTP requests for the API from parameter objects.
        sync_client (PDFGateHTTPClientSync):
            Synchronous HTTP client that handles HTTP errors.
        async_client (PDFGateHTTPClientAsync):
            Asynchronous HTTP client that handles HTTP errors.
    """

    def __init__(self, api_key: str):
        """Initialize a PDFGate client.

        Args:
            api_key: The API key to use. Must start with 'live_' or 'test_'.

        Raises:
            PDFGateError: If the API key is invalid.
        """
        self.domain = get_domain_from_api_key(api_key)
        self.api_key = api_key
        self.request_builder = RequestBuilder(api_key=api_key)
        self.sync_client = PDFGateHTTPClientSync(api_key=api_key)
        self.async_client = PDFGateHTTPClientAsync(api_key=api_key)

    def get_document(self, params: GetDocumentParams) -> PDFGateDocument:
        """Retrieve a stored document’s metadata (and optionally a fresh pre-signed download URL).

        Returns:
            A `PDFGateDocument` parsed from the JSON response.

        Raises:
            PDFGateError: If the HTTP request fails (including non-2xx responses) or if
                there is a network/connection error. The error includes status code
                and message when available.
        """
        request = self.request_builder.build_get_document(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    async def get_document_async(self, params: GetDocumentParams) -> PDFGateDocument:
        """Retrieve a stored document’s metadata (and optionally a fresh pre-signed download URL).

        Returns:
            A `PDFGateDocument` parsed from the JSON response.

        Raises:
            PDFGateError: If the HTTP request fails (including non-2xx responses) or if
                there is a network/connection error. The error includes status code
                and message when available.
        """
        request = self.request_builder.build_get_document(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def get_file(self, params: GetFileParams) -> bytes:
        """Download a raw PDF file by its document ID.

        Important: Accessing stored generated files requires enabling
        “Save files” in the PDFGate Dashboard settings (disabled by default).

        Returns:
            The raw bytes of the file.
        """
        request = self.request_builder.build_get_file(params.document_id)
        response = self.sync_client.try_make_request(request=request)

        return response.content

    async def get_file_async(self, params: GetFileParams) -> bytes:
        """Download a raw PDF file by its document ID.

        Important: Accessing stored generated files requires enabling
        “Save files” in the PDFGate Dashboard settings (disabled by default).

        Returns:
            The raw bytes of the file.
        """
        request = self.request_builder.build_get_file(params.document_id)
        response = await self.async_client.try_make_request_async(request=request)

        return response.content

    def generate_pdf(self, params: GeneratePDFParams) -> PDFGateDocument:
        """Generate a PDF from a URL or raw HTML.

        Returns:
            A `PDFGateDocument` parsed from the JSON response.
        """
        if not params.html and not params.url:
            raise ParamsValidationError(
                "Either the 'html' or 'url' parameters must be provided to generate a PDF."
            )

        request = self.request_builder.build_generate_pdf(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    async def generate_pdf_async(self, params: GeneratePDFParams) -> PDFGateDocument:
        """Generate a PDF from a URL or raw HTML.

        Returns:
            A `PDFGateDocument` parsed from the JSON response.
        """
        if not params.html and not params.url:
            raise ParamsValidationError(
                "Either the 'html' or 'url' parameters must be provided to generate a PDF."
            )

        request = self.request_builder.build_generate_pdf(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def flatten_pdf(self, params: FlattenPDFParams) -> PDFGateDocument:
        """Flatten an interactive PDF into a static, non-editable PDF.

        Args:
            params: A `FlattenPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_flatten_pdf(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    async def flatten_pdf_async(self, params: FlattenPDFParams) -> PDFGateDocument:
        """Flatten an interactive PDF into a static, non-editable PDF.

        Provide ``field_names`` to flatten only those specific form fields while
        leaving the rest of the form interactive; omit it to flatten everything.

        Args:
            params: A `FlattenPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_flatten_pdf(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def add_form_fields(self, params: AddFormFieldsParams) -> PDFGateDocument:
        """Add interactive form fields to a PDF.

        Two complementary ways to add fields:
            - ``field_overrides``: customize placeholder fields detected in the PDF,
              keyed by field name.
            - ``fields``: place fields at explicit ``x``/``y`` positions on a page.

        PDFGate creates a new document with the added fields (the original is
        left untouched).

        Args:
            params: An `AddFormFieldsParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_add_form_fields(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    async def add_form_fields_async(
        self, params: AddFormFieldsParams
    ) -> PDFGateDocument:
        """Add interactive form fields to a PDF.

        Two complementary ways to add fields:
            - ``field_overrides``: customize placeholder fields detected in the PDF,
              keyed by field name.
            - ``fields``: place fields at explicit ``x``/``y`` positions on a page.

        PDFGate creates a new document with the added fields (the original is
        left untouched).

        Args:
            params: An `AddFormFieldsParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_add_form_fields(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def delete_document(self, params: DeleteDocumentParams) -> None:
        """Permanently delete a stored document.

        A document referenced by a draft or in-progress envelope cannot be
        deleted until those envelopes are completed or expired.

        Args:
            params: A `DeleteDocumentParams` instance.
        """
        request = self.request_builder.build_delete_document(params)
        self.sync_client.try_make_request(request)

    async def delete_document_async(self, params: DeleteDocumentParams) -> None:
        """Permanently delete a stored document.

        A document referenced by a draft or in-progress envelope cannot be
        deleted until those envelopes are completed or expired.

        Args:
            params: A `DeleteDocumentParams` instance.
        """
        request = self.request_builder.build_delete_document(params)
        await self.async_client.try_make_request_async(request)

    def extract_pdf_form_data(self, params: ExtractPDFFormDataParams) -> Any:
        """Extract form field data from a fillable PDF and return it as JSON.

        Args:
            params: A `ExtractPDFFormDataParams` instance.

        Returns:
            JSON object mapping form field names to their values.
        """
        request = self.request_builder.build_extract_pdf_form_data(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_json_response(response)

        return result

    async def extract_pdf_form_data_async(
        self, params: ExtractPDFFormDataParams
    ) -> Any:
        """Extract form field data from a fillable PDF and return it as JSON.

        Args:
            params: A `ExtractPDFFormDataParams` instance.

        Returns:
            JSON object mapping form field names to their values.
        """
        request = self.request_builder.build_extract_pdf_form_data(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_json_response(response)

        return result

    def protect_pdf(self, params: ProtectPDFParams) -> PDFGateDocument:
        """Protect a PDF using encryption + optional permission restrictions.

        Security options highlights:
            - `algorithm`: `"AES256"` (default) or `"AES128"`.
            - `user_password`: password required to open the PDF (optional).
            - `owner_password`: full control password; required in some cases (e.g., AES256 with `user_password`).
            - Restrictions: `disable_print`, `disable_copy`, `disable_editing`.
            - `encrypt_metadata`: whether PDF metadata is encrypted (default `False`).

        Args:
            params: A `ProtectPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_protect_pdf(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    async def protect_pdf_async(self, params: ProtectPDFParams) -> PDFGateDocument:
        """Protect a PDF using encryption + optional permission restrictions.

        Security options highlights:
            - `algorithm`: `"AES256"` (default) or `"AES128"`.
            - `user_password`: password required to open the PDF (optional).
            - `owner_password`: full control password; required in some cases (e.g., AES256 with `user_password`).
            - Restrictions: `disable_print`, `disable_copy`, `disable_editing`.
            - `encrypt_metadata`: whether PDF metadata is encrypted (default `False`).

        Args:
            params: A `ProtectPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_protect_pdf(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def compress_pdf(self, params: CompressPDFParams) -> PDFGateDocument:
        """Compress a PDF document to reduce its size without changing its visual content.

        Args:
            params: A `CompressPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_compress_pdf(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    async def compress_pdf_async(self, params: CompressPDFParams) -> PDFGateDocument:
        """Compress a PDF document to reduce its size without changing its visual content.

        Args:
            params: A `CompressPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_compress_pdf(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def watermark_pdf(self, params: WatermarkPDFParams) -> PDFGateDocument:
        """Apply a text or image watermark to a PDF.

        Watermark configuration highlights:
            - `type` is required: `"text"` or `"image"`.
            - For text watermarks: `text` required when `type="text"`.
            - For image watermarks: upload `watermark` image file (`.png`, `.jpg`, `.jpeg`).
            - Optional: `font` (standard PDF fonts), `fontFile`
            (`.ttf`/`.otf` overrides `font`), `fontSize`, `fontColor`,
            `opacity` (0..1), `xPosition`, `yPosition`, `imageWidth`, `imageHeight`,
            `rotate` (0..360).

        Args:
            params: A `WatermarkPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_watermark_pdf(params)
        response = self.sync_client.try_make_request(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    async def watermark_pdf_async(self, params: WatermarkPDFParams) -> PDFGateDocument:
        """Apply a text or image watermark to a PDF.

        Watermark configuration highlights:
            - `type` is required: `"text"` or `"image"`.
            - For text watermarks: `text` required when `type="text"`.
            - For image watermarks: upload `watermark` image file (`.png`, `.jpg`, `.jpeg`).
            - Optional: `font` (standard PDF fonts), `fontFile`
            (`.ttf`/`.otf` overrides `font`), `fontSize`, `fontColor`,
            `opacity` (0..1), `xPosition`, `yPosition`, `imageWidth`, `imageHeight`,
            `rotate` (0..360).

        Args:
            params: A `WatermarkPDFParams` instance.

        Returns:
            A `PDFGateDocument` instance.
        """
        request = self.request_builder.build_watermark_pdf(params)
        response = await self.async_client.try_make_request_async(request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def upload_file(self, params: UploadFileParams) -> PDFGateDocument:
        """Upload a raw PDF file.

        Important: Accessing stored generated files requires enabling
        “Save files” in the PDFGate Dashboard settings (disabled by default).

        Args:
            params: Upload parameters. When both `file` and `url` are provided,
                `file` is prioritized and the request is sent as multipart.

        Returns:
            The metadata of the file so you can reference it on further calls.
        """
        request = self.request_builder.build_upload_file(params)
        response = self.sync_client.try_make_request(request=request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def create_envelope(self, params: CreateEnvelopeParams) -> PDFGateEnvelope:
        """Create a signing envelope from one or more source documents.

        Each recipient is given either as ``email`` and ``name`` or as the
        ``recipient_id`` of a stored recipient. Recipients marked ``embedded``
        receive no email and get their signing links via
        :meth:`create_embed_link` after sending.

        Args:
            params: Envelope creation parameters including documents, recipients,
                requester name, and optional metadata.

        Returns:
            The created envelope in ``created`` status.
        """
        request = self.request_builder.build_create_envelope(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_envelope_response(response)

    def get_envelope(self, params: GetEnvelopeParams) -> PDFGateEnvelope:
        """Retrieve the current state of a signing envelope.

        Args:
            params: Envelope lookup parameters including the envelope ID.

        Returns:
            The current envelope state returned by the API.
        """
        request = self.request_builder.build_get_envelope(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_envelope_response(response)

    async def create_envelope_async(
        self, params: CreateEnvelopeParams
    ) -> PDFGateEnvelope:
        """Create a signing envelope from one or more source documents.

        Each recipient is given either as ``email`` and ``name`` or as the
        ``recipient_id`` of a stored recipient. Recipients marked ``embedded``
        receive no email and get their signing links via
        :meth:`create_embed_link` after sending.

        Args:
            params: Envelope creation parameters including documents, recipients,
                requester name, and optional metadata.

        Returns:
            The created envelope in ``created`` status.
        """
        request = self.request_builder.build_create_envelope(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_envelope_response(response)

    async def get_envelope_async(self, params: GetEnvelopeParams) -> PDFGateEnvelope:
        """Retrieve the current state of a signing envelope.

        Args:
            params: Envelope lookup parameters including the envelope ID.

        Returns:
            The current envelope state returned by the API.
        """
        request = self.request_builder.build_get_envelope(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_envelope_response(response)

    def send_envelope(self, params: SendEnvelopeParams) -> PDFGateEnvelope:
        """Send a signing envelope to all configured recipients.

        Embedded recipients receive no email; create their signing links with
        :meth:`create_embed_link` after sending. On documents with a
        ``signing_order`` only the first recipients are emailed; later
        recipients are activated as earlier ones sign.

        Args:
            params: Envelope send parameters including the envelope ID.

        Returns:
            The updated envelope in ``in_progress`` or a later status.
        """
        request = self.request_builder.build_send_envelope(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_envelope_response(response)

    async def send_envelope_async(self, params: SendEnvelopeParams) -> PDFGateEnvelope:
        """Send a signing envelope to all configured recipients.

        Embedded recipients receive no email; create their signing links with
        :meth:`create_embed_link` after sending. On documents with a
        ``signing_order`` only the first recipients are emailed; later
        recipients are activated as earlier ones sign.

        Args:
            params: Envelope send parameters including the envelope ID.

        Returns:
            The updated envelope in ``in_progress`` or a later status.
        """
        request = self.request_builder.build_send_envelope(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_envelope_response(response)

    def void_envelope(self, params: VoidEnvelopeParams) -> PDFGateEnvelope:
        """Void (cancel) an envelope in ``created`` or ``in_progress`` status.

        Recipients who have not signed yet are notified by email and their
        signing links stop working. Documents already signed by all recipients
        are not affected. The optional reason is visible to recipients. This
        action cannot be undone.

        Args:
            params: Envelope void parameters including the envelope ID and an
                optional reason.

        Returns:
            The updated envelope in ``voided`` status.
        """
        request = self.request_builder.build_void_envelope(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_envelope_response(response)

    async def void_envelope_async(self, params: VoidEnvelopeParams) -> PDFGateEnvelope:
        """Void (cancel) an envelope in ``created`` or ``in_progress`` status.

        Recipients who have not signed yet are notified by email and their
        signing links stop working. Documents already signed by all recipients
        are not affected. The optional reason is visible to recipients. This
        action cannot be undone.

        Args:
            params: Envelope void parameters including the envelope ID and an
                optional reason.

        Returns:
            The updated envelope in ``voided`` status.
        """
        request = self.request_builder.build_void_envelope(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_envelope_response(response)

    def delete_envelope(self, params: DeleteEnvelopeParams) -> None:
        """Permanently delete an envelope and the files it produced.

        The signed documents and audit logs are removed from storage, recipient
        data is anonymized, and recipients lose access. Source documents are not
        deleted. Only envelopes in ``draft``, ``completed``, ``expired``, or
        ``voided`` status can be deleted — void an active envelope first. This
        action cannot be undone.

        Args:
            params: Envelope delete parameters including the envelope ID.
        """
        request = self.request_builder.build_delete_envelope(params)
        self.sync_client.try_make_request(request=request)

    async def delete_envelope_async(self, params: DeleteEnvelopeParams) -> None:
        """Permanently delete an envelope and the files it produced.

        The signed documents and audit logs are removed from storage, recipient
        data is anonymized, and recipients lose access. Source documents are not
        deleted. Only envelopes in ``draft``, ``completed``, ``expired``, or
        ``voided`` status can be deleted — void an active envelope first. This
        action cannot be undone.

        Args:
            params: Envelope delete parameters including the envelope ID.
        """
        request = self.request_builder.build_delete_envelope(params)
        await self.async_client.try_make_request_async(request=request)

    def create_embed_link(self, params: CreateEmbedLinkParams) -> EmbedLinkResponse:
        """Create a short-lived signing link for an embedded recipient.

        Render the returned URL in an iframe inside your application. The
        envelope must be in ``in_progress`` status and the link expires after
        10 minutes, so create it when the signer is ready (one link per signing
        session). When the session ends the iframe redirects to ``return_url``
        with ``event`` (``signing_complete``, ``voided``, ``expired`` or
        ``not_found``), ``envelopeId``, ``documentId`` and ``recipientId``
        appended as query parameters; existing ``return_url`` query parameters
        are preserved. On documents with a ``signing_order`` the link can only
        be created once it is the recipient's turn (the API returns an error
        before that); the ``envelope.recipient.activated`` webhook signals
        that moment.

        Args:
            params: Embed link parameters including the envelope ID, document
                ID, recipient ID, and return URL.

        Returns:
            The embed link with the signing ``url`` and its ``expires_at``.
        """
        request = self.request_builder.build_create_embed_link(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_embed_link_response(response)

    async def create_embed_link_async(
        self, params: CreateEmbedLinkParams
    ) -> EmbedLinkResponse:
        """Create a short-lived signing link for an embedded recipient.

        Render the returned URL in an iframe inside your application. The
        envelope must be in ``in_progress`` status and the link expires after
        10 minutes, so create it when the signer is ready (one link per signing
        session). When the session ends the iframe redirects to ``return_url``
        with ``event`` (``signing_complete``, ``voided``, ``expired`` or
        ``not_found``), ``envelopeId``, ``documentId`` and ``recipientId``
        appended as query parameters; existing ``return_url`` query parameters
        are preserved. On documents with a ``signing_order`` the link can only
        be created once it is the recipient's turn (the API returns an error
        before that); the ``envelope.recipient.activated`` webhook signals
        that moment.

        Args:
            params: Embed link parameters including the envelope ID, document
                ID, recipient ID, and return URL.

        Returns:
            The embed link with the signing ``url`` and its ``expires_at``.
        """
        request = self.request_builder.build_create_embed_link(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_embed_link_response(response)

    def change_envelope_recipient(
        self, params: ChangeEnvelopeRecipientParams
    ) -> PDFGateEnvelope:
        """Replace an envelope recipient who has not signed with another recipient.

        The envelope must be in ``created`` or ``in_progress`` status. A
        recipient who has signed a document cannot be changed on that
        document. The new recipient is an existing recipient and must be
        different from ``recipient_id``; create a new person with
        :meth:`create_recipient` first. The new recipient keeps the role,
        fields and signing order of the previous one. Without
        ``document_ids`` the change applies to every document of the envelope
        that the recipient has not signed; the change applies to all of the
        documents or to none.

        An embedded recipient stays embedded. Embed links created before the
        change stop working, so always create a new one with
        :meth:`create_embed_link` and the ``recipient_id`` of the new
        recipient. Each changed document triggers the
        ``envelope.recipient.changed`` webhook event.

        Args:
            params: Change recipient parameters including the envelope ID, the
                ID of the recipient to replace, the ID of the new recipient
                and the optional document IDs.

        Returns:
            The updated envelope.
        """
        request = self.request_builder.build_change_envelope_recipient(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_envelope_response(response)

    async def change_envelope_recipient_async(
        self, params: ChangeEnvelopeRecipientParams
    ) -> PDFGateEnvelope:
        """Replace an envelope recipient who has not signed with another recipient.

        The envelope must be in ``created`` or ``in_progress`` status. A
        recipient who has signed a document cannot be changed on that
        document. The new recipient is an existing recipient and must be
        different from ``recipient_id``; create a new person with
        :meth:`create_recipient` first. The new recipient keeps the role,
        fields and signing order of the previous one. Without
        ``document_ids`` the change applies to every document of the envelope
        that the recipient has not signed; the change applies to all of the
        documents or to none.

        An embedded recipient stays embedded. Embed links created before the
        change stop working, so always create a new one with
        :meth:`create_embed_link` and the ``recipient_id`` of the new
        recipient. Each changed document triggers the
        ``envelope.recipient.changed`` webhook event.

        Args:
            params: Change recipient parameters including the envelope ID, the
                ID of the recipient to replace, the ID of the new recipient
                and the optional document IDs.

        Returns:
            The updated envelope.
        """
        request = self.request_builder.build_change_envelope_recipient(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_envelope_response(response)

    def create_branding(self, params: CreateBrandingParams) -> PDFGateBranding:
        """Create a branding: a logo and an optional colour for envelopes.

        The branding is shown in the signing emails, on the signing page and
        in the audit log of an envelope, in place of the PDFGate ones. Use it
        on an envelope with ``branding_id``, or set ``is_default`` to use it
        for every envelope created without one.

        Args:
            params: Branding creation parameters including the name, the logo
                file and an optional colour, default mark and metadata.

        Returns:
            The created branding.
        """
        request = self.request_builder.build_create_branding(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_branding_response(response)

    async def create_branding_async(
        self, params: CreateBrandingParams
    ) -> PDFGateBranding:
        """Create a branding: a logo and an optional colour for envelopes.

        The branding is shown in the signing emails, on the signing page and
        in the audit log of an envelope, in place of the PDFGate ones. Use it
        on an envelope with ``branding_id``, or set ``is_default`` to use it
        for every envelope created without one.

        Args:
            params: Branding creation parameters including the name, the logo
                file and an optional colour, default mark and metadata.

        Returns:
            The created branding.
        """
        request = self.request_builder.build_create_branding(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_branding_response(response)

    def list_brandings(self) -> BrandingListResponse:
        """List the brandings of the account, newest first.

        Returns:
            An object with the ``brandings`` of the account.
        """
        request = self.request_builder.build_list_brandings()
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_branding_list_response(response)

    async def list_brandings_async(self) -> BrandingListResponse:
        """List the brandings of the account, newest first.

        Returns:
            An object with the ``brandings`` of the account.
        """
        request = self.request_builder.build_list_brandings()
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_branding_list_response(response)

    def get_branding(self, params: GetBrandingParams) -> PDFGateBranding:
        """Fetch a branding by ID.

        Args:
            params: Branding get parameters including the branding ID.

        Returns:
            The branding.
        """
        request = self.request_builder.build_get_branding(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_branding_response(response)

    async def get_branding_async(self, params: GetBrandingParams) -> PDFGateBranding:
        """Fetch a branding by ID.

        Args:
            params: Branding get parameters including the branding ID.

        Returns:
            The branding.
        """
        request = self.request_builder.build_get_branding(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_branding_response(response)

    def update_branding(self, params: UpdateBrandingParams) -> PDFGateBranding:
        """Update a branding. Only the fields you set change.

        The change applies to every envelope that uses the branding,
        including the ones already sent. The address of a replaced logo keeps
        working. The ending of ``logo_url`` follows the file type, so it
        changes when a PNG is replaced with a JPG. The new image can take up
        to 10 minutes to appear. An empty ``primary_color`` removes the
        colour.

        Args:
            params: Branding update parameters including the branding ID and
                the fields to change.

        Returns:
            The updated branding.
        """
        request = self.request_builder.build_update_branding(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_branding_response(response)

    async def update_branding_async(
        self, params: UpdateBrandingParams
    ) -> PDFGateBranding:
        """Update a branding. Only the fields you set change.

        The change applies to every envelope that uses the branding,
        including the ones already sent. The address of a replaced logo keeps
        working. The ending of ``logo_url`` follows the file type, so it
        changes when a PNG is replaced with a JPG. The new image can take up
        to 10 minutes to appear. An empty ``primary_color`` removes the
        colour.

        Args:
            params: Branding update parameters including the branding ID and
                the fields to change.

        Returns:
            The updated branding.
        """
        request = self.request_builder.build_update_branding(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_branding_response(response)

    def delete_branding(self, params: DeleteBrandingParams) -> None:
        """Delete a branding.

        Envelopes that used it show the PDFGate logo and colour again.

        Args:
            params: Branding delete parameters including the branding ID.
        """
        request = self.request_builder.build_delete_branding(params)
        self.sync_client.try_make_request(request=request)

    async def delete_branding_async(self, params: DeleteBrandingParams) -> None:
        """Delete a branding.

        Envelopes that used it show the PDFGate logo and colour again.

        Args:
            params: Branding delete parameters including the branding ID.
        """
        request = self.request_builder.build_delete_branding(params)
        await self.async_client.try_make_request_async(request=request)

    def create_signing_template(
        self, params: CreateSigningTemplateParams
    ) -> PDFGateSigningTemplate:
        """Create a signing template from stored documents with fillable fields.

        A signing template holds one or more documents with their fields and
        roles, and is sent for signing more than once. The template gets its
        own copy of each source document, so a later change or deletion of a
        source document does not change the template. The roles of a template
        document come from the ``role`` of its fields. A document whose fields
        have no role gets one role named ``Recipient 1``.

        Args:
            params: Signing template creation parameters including the name,
                the stored documents to copy and optional metadata.

        Returns:
            The created signing template.
        """
        request = self.request_builder.build_create_signing_template(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_signing_template_response(response)

    async def create_signing_template_async(
        self, params: CreateSigningTemplateParams
    ) -> PDFGateSigningTemplate:
        """Create a signing template from stored documents with fillable fields.

        A signing template holds one or more documents with their fields and
        roles, and is sent for signing more than once. The template gets its
        own copy of each source document, so a later change or deletion of a
        source document does not change the template. The roles of a template
        document come from the ``role`` of its fields. A document whose fields
        have no role gets one role named ``Recipient 1``.

        Args:
            params: Signing template creation parameters including the name,
                the stored documents to copy and optional metadata.

        Returns:
            The created signing template.
        """
        request = self.request_builder.build_create_signing_template(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_signing_template_response(response)

    def list_signing_templates(
        self, params: Optional[ListSigningTemplatesParams] = None
    ) -> SigningTemplateListResponse:
        """List the signing templates of the account, newest first.

        Signing templates built in the dashboard are returned too.

        Args:
            params: Optional list parameters with the ``page`` to return,
                starting from 1, and the ``limit`` of signing templates per
                page, from 1 to 100. Defaults to page 1 and a limit of 20.

        Returns:
            An object with the ``signing_templates`` of the page and the
            ``pagination``.
        """
        request = self.request_builder.build_list_signing_templates(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_signing_template_list_response(response)

    async def list_signing_templates_async(
        self, params: Optional[ListSigningTemplatesParams] = None
    ) -> SigningTemplateListResponse:
        """List the signing templates of the account, newest first.

        Signing templates built in the dashboard are returned too.

        Args:
            params: Optional list parameters with the ``page`` to return,
                starting from 1, and the ``limit`` of signing templates per
                page, from 1 to 100. Defaults to page 1 and a limit of 20.

        Returns:
            An object with the ``signing_templates`` of the page and the
            ``pagination``.
        """
        request = self.request_builder.build_list_signing_templates(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_signing_template_list_response(response)

    def get_signing_template(
        self, params: GetSigningTemplateParams
    ) -> PDFGateSigningTemplate:
        """Fetch a signing template by ID, with its documents, the roles of
        each document and the fields of each role.

        Args:
            params: Signing template get parameters including the signing
                template ID.

        Returns:
            The signing template.
        """
        request = self.request_builder.build_get_signing_template(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_signing_template_response(response)

    async def get_signing_template_async(
        self, params: GetSigningTemplateParams
    ) -> PDFGateSigningTemplate:
        """Fetch a signing template by ID, with its documents, the roles of
        each document and the fields of each role.

        Args:
            params: Signing template get parameters including the signing
                template ID.

        Returns:
            The signing template.
        """
        request = self.request_builder.build_get_signing_template(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_signing_template_response(response)

    def update_signing_template(
        self, params: UpdateSigningTemplateParams
    ) -> PDFGateSigningTemplate:
        """Update a signing template. Only the fields you set change, and at
        least one of ``name``, ``metadata`` and ``documents`` is needed.

        ``metadata`` replaces the stored metadata as a whole. ``documents``
        replaces every document of the template with new copies, and each new
        document gets a new ``document_id``. Envelopes created before the
        update keep their own documents and their template version.

        Args:
            params: Signing template update parameters including the signing
                template ID and the fields to change.

        Returns:
            The updated signing template.
        """
        request = self.request_builder.build_update_signing_template(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_signing_template_response(response)

    async def update_signing_template_async(
        self, params: UpdateSigningTemplateParams
    ) -> PDFGateSigningTemplate:
        """Update a signing template. Only the fields you set change, and at
        least one of ``name``, ``metadata`` and ``documents`` is needed.

        ``metadata`` replaces the stored metadata as a whole. ``documents``
        replaces every document of the template with new copies, and each new
        document gets a new ``document_id``. Envelopes created before the
        update keep their own documents and their template version.

        Args:
            params: Signing template update parameters including the signing
                template ID and the fields to change.

        Returns:
            The updated signing template.
        """
        request = self.request_builder.build_update_signing_template(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_signing_template_response(response)

    def delete_signing_template(self, params: DeleteSigningTemplateParams) -> None:
        """Delete a signing template and the files of its documents.

        Envelopes created from the template are not affected. Each one has
        its own copy of the documents and keeps the ID and the version of the
        template.

        Args:
            params: Signing template delete parameters including the signing
                template ID.
        """
        request = self.request_builder.build_delete_signing_template(params)
        self.sync_client.try_make_request(request=request)

    async def delete_signing_template_async(
        self, params: DeleteSigningTemplateParams
    ) -> None:
        """Delete a signing template and the files of its documents.

        Envelopes created from the template are not affected. Each one has
        its own copy of the documents and keeps the ID and the version of the
        template.

        Args:
            params: Signing template delete parameters including the signing
                template ID.
        """
        request = self.request_builder.build_delete_signing_template(params)
        await self.async_client.try_make_request_async(request=request)

    def create_signing_template_envelope(
        self, params: CreateSigningTemplateEnvelopeParams
    ) -> PDFGateEnvelope:
        """Create an envelope from a signing template.

        The parameters are the ones of :meth:`create_envelope` with one
        difference. A document is named with the ``document_id`` it has in the
        template, in place of a ``source_document_id``. The request must
        include every document of the template, each one once. Every recipient
        needs a ``role`` of that document, and every role needs exactly one
        recipient. Use :meth:`get_signing_template` to read the documents and
        the roles.

        The envelope gets its own copy of every document and is created in the
        ``created`` status. Call :meth:`send_envelope` to send it. The returned
        envelope carries ``template``, with the ID of the template and the
        version it had when the envelope was created.

        Args:
            params: Envelope creation parameters including the signing
                template ID, every document of the template with one recipient
                for each role, the requester name and optional metadata.

        Returns:
            The created envelope in ``created`` status.
        """
        request = self.request_builder.build_create_signing_template_envelope(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_envelope_response(response)

    async def create_signing_template_envelope_async(
        self, params: CreateSigningTemplateEnvelopeParams
    ) -> PDFGateEnvelope:
        """Create an envelope from a signing template.

        The parameters are the ones of :meth:`create_envelope` with one
        difference. A document is named with the ``document_id`` it has in the
        template, in place of a ``source_document_id``. The request must
        include every document of the template, each one once. Every recipient
        needs a ``role`` of that document, and every role needs exactly one
        recipient. Use :meth:`get_signing_template` to read the documents and
        the roles.

        The envelope gets its own copy of every document and is created in the
        ``created`` status. Call :meth:`send_envelope` to send it. The returned
        envelope carries ``template``, with the ID of the template and the
        version it had when the envelope was created.

        Args:
            params: Envelope creation parameters including the signing
                template ID, every document of the template with one recipient
                for each role, the requester name and optional metadata.

        Returns:
            The created envelope in ``created`` status.
        """
        request = self.request_builder.build_create_signing_template_envelope(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_envelope_response(response)

    def create_recipient(self, params: CreateRecipientParams) -> PDFGateRecipient:
        """Store a recipient in your account so envelopes can reference them.

        Emails are not unique; every call creates a new recipient. List
        existing recipients first when reuse is intended.

        Args:
            params: Recipient creation parameters including the email and an
                optional name and metadata.

        Returns:
            The created recipient.
        """
        request = self.request_builder.build_create_recipient(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_recipient_response(response)

    async def create_recipient_async(
        self, params: CreateRecipientParams
    ) -> PDFGateRecipient:
        """Store a recipient in your account so envelopes can reference them.

        Emails are not unique; every call creates a new recipient. List
        existing recipients first when reuse is intended.

        Args:
            params: Recipient creation parameters including the email and an
                optional name and metadata.

        Returns:
            The created recipient.
        """
        request = self.request_builder.build_create_recipient(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_recipient_response(response)

    def list_recipients(self, params: ListRecipientsParams) -> RecipientListResponse:
        """List stored recipients with the given email, oldest first.

        The email lookup is case-insensitive.

        Args:
            params: Recipient list parameters including the email to look up.

        Returns:
            An object with the matching ``recipients``.
        """
        request = self.request_builder.build_list_recipients(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_recipient_list_response(response)

    async def list_recipients_async(
        self, params: ListRecipientsParams
    ) -> RecipientListResponse:
        """List stored recipients with the given email, oldest first.

        The email lookup is case-insensitive.

        Args:
            params: Recipient list parameters including the email to look up.

        Returns:
            An object with the matching ``recipients``.
        """
        request = self.request_builder.build_list_recipients(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_recipient_list_response(response)

    def get_recipient(self, params: GetRecipientParams) -> PDFGateRecipient:
        """Retrieve a stored recipient by ID.

        Args:
            params: Recipient lookup parameters including the recipient ID.

        Returns:
            The recipient.
        """
        request = self.request_builder.build_get_recipient(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_recipient_response(response)

    async def get_recipient_async(self, params: GetRecipientParams) -> PDFGateRecipient:
        """Retrieve a stored recipient by ID.

        Args:
            params: Recipient lookup parameters including the recipient ID.

        Returns:
            The recipient.
        """
        request = self.request_builder.build_get_recipient(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_recipient_response(response)

    def update_recipient(self, params: UpdateRecipientParams) -> PDFGateRecipient:
        """Update a stored recipient's name or metadata.

        The email cannot be changed. Existing envelopes are not affected; they
        keep the recipient name they were created with.

        Args:
            params: Recipient update parameters including the recipient ID and
                the fields to update.

        Returns:
            The updated recipient.
        """
        request = self.request_builder.build_update_recipient(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_recipient_response(response)

    async def update_recipient_async(
        self, params: UpdateRecipientParams
    ) -> PDFGateRecipient:
        """Update a stored recipient's name or metadata.

        The email cannot be changed. Existing envelopes are not affected; they
        keep the recipient name they were created with.

        Args:
            params: Recipient update parameters including the recipient ID and
                the fields to update.

        Returns:
            The updated recipient.
        """
        request = self.request_builder.build_update_recipient(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_recipient_response(response)

    def delete_recipient(self, params: DeleteRecipientParams) -> None:
        """Delete a stored recipient.

        The record is kept with its personal data removed, so later reads
        return a 404 error and a new envelope to the same address creates a
        fresh recipient. Envelopes already sent are not affected. A recipient
        with an active stored signature or a pending enrolment cannot be
        deleted: call :meth:`remove_recipient_signature` first.

        Args:
            params: Recipient delete parameters including the recipient ID.
        """
        request = self.request_builder.build_delete_recipient(params)
        self.sync_client.try_make_request(request=request)

    async def delete_recipient_async(self, params: DeleteRecipientParams) -> None:
        """Delete a stored recipient.

        The record is kept with its personal data removed, so later reads
        return a 404 error and a new envelope to the same address creates a
        fresh recipient. Envelopes already sent are not affected. A recipient
        with an active stored signature or a pending enrolment cannot be
        deleted: call :meth:`remove_recipient_signature` first.

        Args:
            params: Recipient delete parameters including the recipient ID.
        """
        request = self.request_builder.build_delete_recipient(params)
        await self.async_client.try_make_request_async(request=request)

    def request_recipient_signature(
        self, params: RequestRecipientSignatureParams
    ) -> PDFGateRecipient:
        """Automatic signing: email the recipient a link to store a reusable
        signature.

        The recipient verifies their email with a one-time code, accepts the
        authorization text and types, draws or uploads their signature. The
        link is valid for 7 days; calling this again replaces a pending
        request. Once the enrolment is complete the
        ``recipient.signature.enrolled`` webhook fires and envelopes can set
        ``auto_sign`` on this recipient. Rejected when the recipient has no
        email or already has an active stored signature.

        Args:
            params: Signature request parameters including the recipient ID.

        Returns:
            The recipient with ``signature.status`` set to ``pending``.
        """
        request = self.request_builder.build_request_recipient_signature(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_recipient_response(response)

    async def request_recipient_signature_async(
        self, params: RequestRecipientSignatureParams
    ) -> PDFGateRecipient:
        """Automatic signing: email the recipient a link to store a reusable
        signature.

        The recipient verifies their email with a one-time code, accepts the
        authorization text and types, draws or uploads their signature. The
        link is valid for 7 days; calling this again replaces a pending
        request. Once the enrolment is complete the
        ``recipient.signature.enrolled`` webhook fires and envelopes can set
        ``auto_sign`` on this recipient. Rejected when the recipient has no
        email or already has an active stored signature.

        Args:
            params: Signature request parameters including the recipient ID.

        Returns:
            The recipient with ``signature.status`` set to ``pending``.
        """
        request = self.request_builder.build_request_recipient_signature(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_recipient_response(response)

    def remove_recipient_signature(
        self, params: RemoveRecipientSignatureParams
    ) -> PDFGateRecipient:
        """Automatic signing: remove the stored signature of a recipient, or
        cancel a pending enrolment.

        Envelopes already waiting on an automatic signature fall back to a
        signing link emailed to the recipient. Removing an active signature
        fires the ``recipient.signature.revoked`` webhook. Idempotent: a
        recipient without a stored signature is returned unchanged.

        Args:
            params: Signature removal parameters including the recipient ID.

        Returns:
            The recipient.
        """
        request = self.request_builder.build_remove_recipient_signature(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_recipient_response(response)

    async def remove_recipient_signature_async(
        self, params: RemoveRecipientSignatureParams
    ) -> PDFGateRecipient:
        """Automatic signing: remove the stored signature of a recipient, or
        cancel a pending enrolment.

        Envelopes already waiting on an automatic signature fall back to a
        signing link emailed to the recipient. Removing an active signature
        fires the ``recipient.signature.revoked`` webhook. Idempotent: a
        recipient without a stored signature is returned unchanged.

        Args:
            params: Signature removal parameters including the recipient ID.

        Returns:
            The recipient.
        """
        request = self.request_builder.build_remove_recipient_signature(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_recipient_response(response)

    async def upload_file_async(self, params: UploadFileParams) -> PDFGateDocument:
        """Upload a raw PDF file.

        Important: Accessing stored generated files requires enabling
        “Save files” in the PDFGate Dashboard settings (disabled by default).

        Args:
            params: Upload parameters. When both `file` and `url` are provided,
                `file` is prioritized and the request is sent as multipart.

        Returns:
            The metadata of the file so you can reference it on further calls.
        """
        request = self.request_builder.build_upload_file(params)
        response = await self.async_client.try_make_request_async(request=request)
        result = ResponseBuilder.build_document_response(response)

        return result

    def create_webhook(self, params: CreateWebhookParams) -> WebhookResponse:
        """Register a webhook endpoint to receive PDFGate event notifications.

        The response includes a ``secret`` (returned only once, at creation
        time) used to verify webhook payloads via :func:`verify_signature`.

        Args:
            params: A `CreateWebhookParams` instance.

        Returns:
            The created webhook, including the signing ``secret``.
        """
        request = self.request_builder.build_create_webhook(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_webhook_response(response)

    async def create_webhook_async(
        self, params: CreateWebhookParams
    ) -> WebhookResponse:
        """Register a webhook endpoint to receive PDFGate event notifications.

        The response includes a ``secret`` (returned only once, at creation
        time) used to verify webhook payloads via :func:`verify_signature`.

        Args:
            params: A `CreateWebhookParams` instance.

        Returns:
            The created webhook, including the signing ``secret``.
        """
        request = self.request_builder.build_create_webhook(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_webhook_response(response)

    def get_webhook(self, params: GetWebhookParams) -> WebhookResponse:
        """Retrieve a registered webhook by ID.

        The ``secret`` is not returned by this endpoint (only at creation time).

        Args:
            params: A `GetWebhookParams` instance.

        Returns:
            The webhook.
        """
        request = self.request_builder.build_get_webhook(params)
        response = self.sync_client.try_make_request(request=request)
        return ResponseBuilder.build_webhook_response(response)

    async def get_webhook_async(self, params: GetWebhookParams) -> WebhookResponse:
        """Retrieve a registered webhook by ID.

        The ``secret`` is not returned by this endpoint (only at creation time).

        Args:
            params: A `GetWebhookParams` instance.

        Returns:
            The webhook.
        """
        request = self.request_builder.build_get_webhook(params)
        response = await self.async_client.try_make_request_async(request=request)
        return ResponseBuilder.build_webhook_response(response)

    def delete_webhook(self, params: DeleteWebhookParams) -> None:
        """Delete a registered webhook.

        Args:
            params: A `DeleteWebhookParams` instance.
        """
        request = self.request_builder.build_delete_webhook(params)
        self.sync_client.try_make_request(request=request)

    async def delete_webhook_async(self, params: DeleteWebhookParams) -> None:
        """Delete a registered webhook.

        Args:
            params: A `DeleteWebhookParams` instance.
        """
        request = self.request_builder.build_delete_webhook(params)
        await self.async_client.try_make_request_async(request=request)
