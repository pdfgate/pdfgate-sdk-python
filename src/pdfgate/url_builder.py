"""URL construction for PDFGate API endpoints."""


class URLBuilder:
    """Helper class to build URLs for the PDFGate API."""

    def __init__(self, domain: str):
        """Create a URL builder using the provided API domain."""
        self.domain = domain

    def get_document_url(self, document_id: str) -> str:
        """Build the URL for accessing a document.

        Args:
            document_id:
                ID of the document.

        Returns:
            Full URL to access the document.
        """
        return f"{self.domain}/document/{document_id}"

    def get_file_url(self, document_id: str) -> str:
        """Build the URL for downloading a document.

        Args:
            document_id:
                ID of the document.

        Returns:
            Full URL to download the document.
        """
        return f"{self.domain}/file/{document_id}"

    def generate_pdf_url(self) -> str:
        """Build the URL for generating a PDF.

        Returns:
            Full URL to generate a PDF.
        """
        return f"{self.domain}/v1/generate/pdf"

    def flatten_pdf_url(self) -> str:
        """Build the URL for flattening a PDF.

        Returns:
            Full URL to flatten a PDF.
        """
        return f"{self.domain}/forms/flatten"

    def extract_pdf_form_data_url(self) -> str:
        """Build the URL for extracting PDF form data.

        Returns:
            Full URL to extract PDF form data.
        """
        return f"{self.domain}/forms/extract-data"

    def add_form_fields_url(self) -> str:
        """Build the URL for adding form fields to a PDF.

        Returns:
            Full URL to add form fields.
        """
        return f"{self.domain}/forms/fields"

    def protect_pdf_url(self) -> str:
        """Build the URL for encrypting a PDF.

        Returns:
            Full URL to encrypt a PDF.
        """
        return f"{self.domain}/protect/pdf"

    def compress_pdf_url(self) -> str:
        """Build the URL for compressing a PDF.

        Returns:
            Full URL to compress a PDF.
        """
        return f"{self.domain}/compress/pdf"

    def watermark_pdf_url(self) -> str:
        """Build the URL for watermarking a PDF.

        Returns:
            Full URL to watermark a PDF.
        """
        return f"{self.domain}/watermark/pdf"

    def upload_file_url(self) -> str:
        """Build the URL for uploading a PDF.

        Returns:
            Full URL to upload a PDF.
        """
        return f"{self.domain}/upload"

    def envelope_url(self) -> str:
        """Build the URL for creating an envelope.

        Returns:
            Full URL to create an envelope.
        """
        return f"{self.domain}/envelope"

    def get_envelope_url(self, envelope_id: str) -> str:
        """Build the URL for fetching an envelope.

        Args:
            envelope_id:
                ID of the envelope to fetch.

        Returns:
            Full URL to fetch an envelope.
        """
        return f"{self.domain}/envelope/{envelope_id}"

    def void_envelope_url(self, envelope_id: str) -> str:
        """Build the URL for voiding an envelope.

        Args:
            envelope_id:
                ID of the envelope to void.

        Returns:
            Full URL to void an envelope.
        """
        return f"{self.domain}/envelope/{envelope_id}/void"

    def send_envelope_url(self, envelope_id: str) -> str:
        """Build the URL for sending an envelope.

        Args:
            envelope_id:
                ID of the envelope to send.

        Returns:
            Full URL to send an envelope.
        """
        return f"{self.domain}/envelope/{envelope_id}/send"

    def embed_link_url(self, envelope_id: str) -> str:
        """Build the URL for creating an embedded signing link.

        Args:
            envelope_id:
                ID of the envelope.

        Returns:
            Full URL to create an embedded signing link.
        """
        return f"{self.domain}/envelope/{envelope_id}/embed-link"

    def change_envelope_recipient_url(self, envelope_id: str) -> str:
        """Build the URL for changing an envelope recipient.

        Args:
            envelope_id:
                ID of the envelope.

        Returns:
            Full URL to change an envelope recipient.
        """
        return f"{self.domain}/envelope/{envelope_id}/change-recipient"

    def branding_url(self) -> str:
        """Build the URL for creating a branding.

        Returns:
            Full URL to create a branding.
        """
        return f"{self.domain}/branding"

    def get_branding_url(self, branding_id: str) -> str:
        """Build the URL for fetching, updating or deleting a branding.

        Args:
            branding_id:
                ID of the branding.

        Returns:
            Full URL to fetch, update or delete a branding.
        """
        return f"{self.domain}/branding/{branding_id}"

    def list_brandings_url(self) -> str:
        """Build the URL for listing the brandings of the account.

        Returns:
            Full URL to list brandings.
        """
        return f"{self.domain}/brandings"

    def signing_template_url(self) -> str:
        """Build the URL for creating a signing template.

        Returns:
            Full URL to create a signing template.
        """
        return f"{self.domain}/signing-template"

    def get_signing_template_url(self, signing_template_id: str) -> str:
        """Build the URL for fetching, updating or deleting a signing template.

        Args:
            signing_template_id:
                ID of the signing template.

        Returns:
            Full URL to fetch, update or delete a signing template.
        """
        return f"{self.domain}/signing-template/{signing_template_id}"

    def list_signing_templates_url(self) -> str:
        """Build the URL for listing the signing templates of the account.

        Returns:
            Full URL to list signing templates.
        """
        return f"{self.domain}/signing-templates"

    def signing_template_envelope_url(self, signing_template_id: str) -> str:
        """Build the URL for creating an envelope from a signing template.

        Args:
            signing_template_id:
                ID of the signing template.

        Returns:
            Full URL to create an envelope from a signing template.
        """
        return f"{self.domain}/signing-template/{signing_template_id}/envelope"

    def recipient_url(self) -> str:
        """Build the URL for creating a stored recipient.

        Returns:
            Full URL to create a recipient.
        """
        return f"{self.domain}/recipient"

    def get_recipient_url(self, recipient_id: str) -> str:
        """Build the URL for fetching or updating a stored recipient.

        Args:
            recipient_id:
                ID of the recipient.

        Returns:
            Full URL to fetch or update a recipient.
        """
        return f"{self.domain}/recipient/{recipient_id}"

    def list_recipients_url(self) -> str:
        """Build the URL for listing stored recipients.

        Returns:
            Full URL to list recipients.
        """
        return f"{self.domain}/recipients"

    def recipient_signature_request_url(self, recipient_id: str) -> str:
        """Build the URL for requesting a recipient's stored signature.

        Args:
            recipient_id:
                ID of the recipient.

        Returns:
            Full URL to email the recipient a signature enrolment link.
        """
        return f"{self.domain}/recipient/{recipient_id}/signature/request"

    def recipient_signature_url(self, recipient_id: str) -> str:
        """Build the URL for removing a recipient's stored signature.

        Args:
            recipient_id:
                ID of the recipient.

        Returns:
            Full URL to remove a stored signature or cancel a pending enrolment.
        """
        return f"{self.domain}/recipient/{recipient_id}/signature"

    def webhook_url(self) -> str:
        """Build the URL for creating a webhook.

        Returns:
            Full URL to create a webhook.
        """
        return f"{self.domain}/webhook"

    def get_webhook_url(self, webhook_id: str) -> str:
        """Build the URL for fetching or deleting a webhook.

        Args:
            webhook_id:
                ID of the webhook.

        Returns:
            Full URL to fetch or delete a webhook.
        """
        return f"{self.domain}/webhook/{webhook_id}"
