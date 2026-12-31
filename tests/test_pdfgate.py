from datetime import datetime
import hashlib
import hmac
import json
import random
from typing import Any, TypedDict, Union
import uuid
import httpx
import pytest
import respx
from pdfgate.config import Config
from pdfgate.errors import (
    PDFGateError,
    ParamsValidationError,
    WebhookSignatureVerificationError,
)
from pdfgate.http_client import PDFGateHTTPClientSync
from pdfgate import verify_signature
from pdfgate.params import (
    AddFormFieldsParams,
    ChangeEnvelopeRecipientParams,
    CreateBrandingParams,
    CreateEmbedLinkParams,
    CreateEnvelopeParams,
    CreateRecipientParams,
    CreateSigningTemplateEnvelopeParams,
    CreateSigningTemplateParams,
    CreateWebhookParams,
    DeleteBrandingParams,
    DeleteDocumentParams,
    DeleteEnvelopeParams,
    DeleteRecipientParams,
    DeleteSigningTemplateParams,
    DeleteWebhookParams,
    EnvelopeDocument,
    EnvelopeRecipient,
    EnvelopeViewer,
    FieldOverride,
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
    ManualFormField,
    RemoveRecipientSignatureParams,
    RequestRecipientSignatureParams,
    SendEnvelopeParams,
    SigningTemplateDocument,
    SigningTemplateEnvelopeDocument,
    SigningTemplateEnvelopeRecipient,
    UpdateBrandingParams,
    UpdateRecipientParams,
    UpdateSigningTemplateParams,
    VoidEnvelopeParams,
    UploadFileParams,
    WatermarkPDFParams,
    WatermarkType,
)
from pdfgate.pdfgate import PDFGate

from pdfgate.request_builder import PDFGateRequest
from pdfgate.responses import (
    DocumentFieldType,
    DocumentStatus,
    SignatureAdoptionMethod,
    StoredSignatureStatus,
    WebhookEventType,
)
from pdfgate.url_builder import URLBuilder


class TestURLBuilder:
    @staticmethod
    def random_file_url() -> str:
        return f"{Config.PRODUCTION_API_DOMAIN}/file/open/{str(uuid.uuid4())}"


class DocumentResponse(TypedDict):
    id: str
    status: str
    createdAt: str
    fileUrl: str
    size: int


class FlattenedDocumentResponse(DocumentResponse):
    derivedFrom: str


@pytest.fixture
def api_key() -> str:
    return f"live_{str(uuid.uuid4())}"


@pytest.fixture(scope="module")
def url_builder() -> URLBuilder:
    return URLBuilder(Config.PRODUCTION_API_DOMAIN)


@pytest.fixture
def document_id() -> str:
    return str(uuid.uuid4())


@pytest.fixture
def client(api_key: str) -> PDFGate:
    return PDFGate(api_key=api_key)


@pytest.fixture
def document_response() -> DocumentResponse:
    return {
        "id": str(uuid.uuid4()),
        "status": random.choice([status.value for status in DocumentStatus]),
        "fileUrl": TestURLBuilder.random_file_url(),
        "size": random.randint(1000, 1000000),
        "createdAt": datetime.now().isoformat(),
    }


@pytest.fixture
def flattened_document_response(document_id: str) -> FlattenedDocumentResponse:
    return {
        "id": str(uuid.uuid4()),
        "status": random.choice([status.value for status in DocumentStatus]),
        "fileUrl": TestURLBuilder.random_file_url(),
        "size": random.randint(1000, 1000000),
        "createdAt": datetime.now().isoformat(),
        "derivedFrom": document_id,
    }


def test_invalid_api_key_raises() -> None:
    with pytest.raises(PDFGateError, match="Invalid API key format"):
        PDFGate("wrong_prefix_213123")


def test_try_make_request_raises_when_request_returns_an_http_error(
    respx_mock: respx.MockRouter,
    api_key: str,
) -> None:
    url = "https://example.com"
    message = "Required field 'pdf' is missing"
    route = respx_mock.get(url)
    route.mock(
        return_value=httpx.Response(
            400, json={"statusCode": 400, "message": message, "error": "Bad Request"}
        )
    )
    httpx_request = httpx.Request("GET", url=url)
    request = PDFGateRequest(request=httpx_request)

    error_message_pattern = rf"HTTP Error.*400.*{message}.*"
    http_client = PDFGateHTTPClientSync(api_key=api_key)
    with pytest.raises(PDFGateError, match=error_message_pattern):
        http_client.try_make_request(request)


@pytest.mark.parametrize(
    "body, match_pattern",
    [
        (
            httpx.ConnectTimeout("Request timed out"),
            r"Request failed.*Request timed out",
        ),
        (
            httpx.ConnectError("Connection failed"),
            r"Request failed.*Connection failed",
        ),
    ],
)
def test_try_make_request_raises_when_request_fails(
    respx_mock: respx.MockRouter,
    api_key: str,
    body: Union[httpx.ConnectTimeout, httpx.ConnectError],
    match_pattern: str,
) -> None:
    url = "https://example.com"
    route = respx_mock.get(url)
    route.mock(side_effect=body)
    httpx_request = httpx.Request("GET", url=url)
    request = PDFGateRequest(request=httpx_request)

    http_client = PDFGateHTTPClientSync(api_key=api_key)
    with pytest.raises(PDFGateError, match=match_pattern):
        http_client.try_make_request(request)


def test_get_document_returns_document(
    client: PDFGate,
    url_builder: URLBuilder,
    document_response: DocumentResponse,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.get_document_url(document_response["id"])
    response_json = dict(document_response)
    route = respx_mock.get(url)
    route.mock(return_value=httpx.Response(200, json=response_json))
    params = GetDocumentParams(document_id=document_response["id"])

    document = client.get_document(params)

    assert document.get("id") == document_response["id"]
    assert document.get("status") == document_response["status"]
    assert document.get("created_at") == document_response["createdAt"]
    assert document.get("file_url") == document_response["fileUrl"]


def test_generate_pdf_raises_when_neither_html_nor_url_provided(
    client: PDFGate,
) -> None:
    params = GeneratePDFParams()

    with pytest.raises(ParamsValidationError):
        client.generate_pdf(params)


def build_signature_header(secret: str, timestamp: int, payload: bytes) -> str:
    signed_payload = f"{timestamp}.{payload.decode('utf-8')}"
    signature = hmac.new(
        secret.encode("utf-8"),
        signed_payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"t={timestamp},v1={signature}"


def test_verify_signature_accepts_valid_signature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "whsecret_test"
    payload = (
        b'{"eventId":"evt_123","event":"document.completed",'
        b'"timestamp":"2026-05-12T10:00:00Z",'
        b'"resource":{"kind":"document","id":"doc_123"},'
        b'"data":{"documentId":"doc_123"}}'
    )
    timestamp = 1_712_345_678
    signature_header = build_signature_header(secret, timestamp, payload)
    monkeypatch.setattr("pdfgate.webhooks.time.time", lambda: timestamp)

    event = verify_signature(
        secret=secret,
        signature_header=signature_header,
        payload=payload,
    )

    assert event.get("event_id") == "evt_123"
    assert event.get("event") == "document.completed"
    assert event.get("timestamp") == "2026-05-12T10:00:00Z"
    assert event.get("resource") == {"kind": "document", "id": "doc_123"}
    assert event.get("data") == {"document_id": "doc_123"}


def test_verify_signature_accepts_any_matching_v1_signature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "whsecret_test"
    payload = b'{"type":"document.completed"}'
    timestamp = 1_712_345_678
    valid_header = build_signature_header(secret, timestamp, payload)
    signature_header = (
        f"t={timestamp},v1=invalidsignature,{valid_header.split(',', 1)[1]}"
    )
    monkeypatch.setattr("pdfgate.webhooks.time.time", lambda: timestamp)

    event = verify_signature(
        secret=secret,
        signature_header=signature_header,
        payload=payload,
    )

    assert event == {"type": "document.completed"}


@pytest.mark.parametrize(
    "signature_header, match",
    [
        ("", "Missing webhook signature header"),
        ("v1=abc123", "Missing timestamp or v1 signature"),
        ("t=abc,v1=abc123", "Invalid webhook signature timestamp"),
    ],
)
def test_verify_signature_raises_for_malformed_header(
    signature_header: str, match: str
) -> None:
    with pytest.raises(WebhookSignatureVerificationError, match=match):
        verify_signature(
            secret="whsecret_test",
            signature_header=signature_header,
            payload=b"{}",
        )


def test_verify_signature_raises_when_signature_is_expired(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "whsecret_test"
    payload = b'{"type":"document.completed"}'
    timestamp = 1_712_345_678
    signature_header = build_signature_header(secret, timestamp, payload)
    monkeypatch.setattr(
        "pdfgate.webhooks.time.time",
        lambda: timestamp + Config.WEBHOOK_SIGNATURE_TOLERANCE_SECONDS + 1,
    )

    with pytest.raises(WebhookSignatureVerificationError, match="expired"):
        verify_signature(
            secret=secret,
            signature_header=signature_header,
            payload=payload,
        )


def test_verify_signature_raises_when_signature_is_invalid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("pdfgate.webhooks.time.time", lambda: 1_712_345_678)

    with pytest.raises(WebhookSignatureVerificationError, match="Invalid webhook"):
        verify_signature(
            secret="whsecret_test",
            signature_header="t=1712345678,v1=deadbeef",
            payload=b'{"type":"document.completed"}',
        )


def test_generate_pdf_returns_json(
    document_response: DocumentResponse,
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.generate_pdf_url()
    route = respx_mock.post(url)
    route.mock(return_value=httpx.Response(201, json=document_response))
    params = GeneratePDFParams(html="<h1>Test</h1>")

    response = client.generate_pdf(params)

    assert isinstance(response, dict)
    assert response.get("id") == document_response["id"]
    assert response.get("status") == document_response["status"]
    assert response.get("created_at") == document_response["createdAt"]
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("jsonResponse") is True


def test_flatten_pdf_by_document_id_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    flattened_document_response: FlattenedDocumentResponse,
    document_id: str,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.flatten_pdf_url()
    route = respx_mock.post(url)
    route.mock(return_value=httpx.Response(201, json=flattened_document_response))
    params = FlattenPDFParams(document_id=document_id)

    response = client.flatten_pdf(params)

    assert isinstance(response, dict)
    assert response.get("id") == flattened_document_response["id"]
    assert response.get("status") == flattened_document_response["status"]
    assert response.get("created_at") == flattened_document_response["createdAt"]
    assert response.get("derived_from") == document_id
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("jsonResponse") is True


def test_watermark_pdf_with_image_sends_watermark_file(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.watermark_pdf_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "completed",
                "type": "watermarked",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = WatermarkPDFParams(
        document_id=str(uuid.uuid4()),
        type=WatermarkType.IMAGE,
        watermark=FileParam(name="watermark.png", data=b"fake-image-bytes"),
    )

    response = client.watermark_pdf(params)

    assert isinstance(response, dict)
    request_body = route.calls.last.request.content
    assert b'name="watermark"' in request_body
    assert b"watermark.png" in request_body
    assert b'name="jsonResponse"' in request_body


def test_watermark_pdf_with_text_sends_font_file(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.watermark_pdf_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "completed",
                "type": "watermarked",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = WatermarkPDFParams(
        document_id=str(uuid.uuid4()),
        type=WatermarkType.TEXT,
        text="Confidential",
        font_file=FileParam(
            name="custom.ttf", data=b"fake-font-bytes", type="font/ttf"
        ),
    )

    response = client.watermark_pdf(params)

    assert isinstance(response, dict)
    request = route.calls.last.request
    assert "multipart/form-data" in request.headers.get("content-type", "")
    request_body = request.content
    assert b'name="fontFile"' in request_body
    assert b"custom.ttf" in request_body
    assert b'name="text"' in request_body
    assert b'name="jsonResponse"' in request_body


def test_send_envelope_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    url = url_builder.send_envelope_url(envelope_id)
    route = respx_mock.post(url)
    response_json = {
        "id": envelope_id,
        "status": "in_progress",
        "documents": [
            {
                "sourceDocumentId": str(uuid.uuid4()),
                "recipients": [
                    {
                        "email": "anna@example.com",
                        "status": "pending",
                        "fields": [],
                    }
                ],
                "status": "pending",
            }
        ],
        "createdAt": datetime.now().isoformat(),
        "metadata": {"customerId": "cus_123", "department": "sales"},
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.send_envelope(SendEnvelopeParams(envelope_id=envelope_id))

    assert isinstance(response, dict)
    assert response.get("id") == envelope_id
    assert response.get("status") == "in_progress"
    assert response.get("created_at") == response_json["createdAt"]
    assert response.get("metadata") == {
        "customer_id": "cus_123",
        "department": "sales",
    }
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {}


def test_void_envelope_sends_reason_and_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    url = url_builder.void_envelope_url(envelope_id)
    route = respx_mock.post(url)
    response_json = {
        "id": envelope_id,
        "status": "voided",
        "documents": [],
        "createdAt": datetime.now().isoformat(),
        "voidedAt": datetime.now().isoformat(),
        "voidReason": "Contract terms changed",
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.void_envelope(
        VoidEnvelopeParams(envelope_id=envelope_id, reason="Contract terms changed")
    )

    assert isinstance(response, dict)
    assert response.get("id") == envelope_id
    assert response.get("status") == "voided"
    assert response.get("void_reason") == "Contract terms changed"
    assert response.get("voided_at") == response_json["voidedAt"]
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "reason": "Contract terms changed"
    }


def test_void_envelope_sends_empty_body_without_reason(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    url = url_builder.void_envelope_url(envelope_id)
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            200,
            json={"id": envelope_id, "status": "voided", "documents": []},
        )
    )

    client.void_envelope(VoidEnvelopeParams(envelope_id=envelope_id))

    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {}


def test_delete_envelope_sends_delete_request(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    url = url_builder.get_envelope_url(envelope_id)
    route = respx_mock.delete(url)
    route.mock(return_value=httpx.Response(200))

    client.delete_envelope(DeleteEnvelopeParams(envelope_id=envelope_id))

    assert route.called


def test_create_embed_link_sends_correct_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    document_id = str(uuid.uuid4())
    recipient_id = str(uuid.uuid4())
    url = url_builder.embed_link_url(envelope_id)
    route = respx_mock.post(url)
    response_json = {
        "url": "https://sign.pdfgate.com/embed/abc123",
        "expiresAt": datetime.now().isoformat(),
    }
    route.mock(return_value=httpx.Response(201, json=response_json))

    response = client.create_embed_link(
        CreateEmbedLinkParams(
            envelope_id=envelope_id,
            document_id=document_id,
            recipient_id=recipient_id,
            return_url="https://example.com/signing/done",
        )
    )

    assert isinstance(response, dict)
    assert response.get("url") == response_json["url"]
    assert response.get("expires_at") == response_json["expiresAt"]
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "documentId": document_id,
        "recipientId": recipient_id,
        "returnUrl": "https://example.com/signing/done",
    }


def test_change_envelope_recipient_sends_recipient_ids_and_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    document_id = str(uuid.uuid4())
    recipient_id = str(uuid.uuid4())
    new_recipient_id = str(uuid.uuid4())
    url = url_builder.change_envelope_recipient_url(envelope_id)
    route = respx_mock.post(url)
    response_json = {
        "id": envelope_id,
        "status": "in_progress",
        "documents": [
            {
                "sourceDocumentId": document_id,
                "recipients": [
                    {
                        "recipientId": new_recipient_id,
                        "email": "maria@example.com",
                        "status": "pending",
                        "fields": [],
                    }
                ],
                "status": "pending",
            }
        ],
        "createdAt": datetime.now().isoformat(),
    }
    route.mock(return_value=httpx.Response(201, json=response_json))

    response = client.change_envelope_recipient(
        ChangeEnvelopeRecipientParams(
            envelope_id=envelope_id,
            recipient_id=recipient_id,
            document_ids=[document_id],
            new_recipient_id=new_recipient_id,
        )
    )

    assert isinstance(response, dict)
    assert response.get("id") == envelope_id
    assert response.get("status") == "in_progress"
    assert response.get("created_at") == response_json["createdAt"]
    documents = response.get("documents", [])
    assert documents[0].get("source_document_id") == document_id
    assert documents[0].get("recipients", [])[0].get("recipient_id") == new_recipient_id
    request = route.calls.last.request
    assert request.method == "POST"
    assert request.url.path == f"/envelope/{envelope_id}/change-recipient"
    assert json.loads(request.content.decode("utf-8")) == {
        "recipientId": recipient_id,
        "documentIds": [document_id],
        "newRecipientId": new_recipient_id,
    }


def test_change_envelope_recipient_omits_document_ids_when_not_given(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    recipient_id = str(uuid.uuid4())
    new_recipient_id = str(uuid.uuid4())
    url = url_builder.change_envelope_recipient_url(envelope_id)
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={"id": envelope_id, "status": "created", "documents": []},
        )
    )

    client.change_envelope_recipient(
        ChangeEnvelopeRecipientParams(
            envelope_id=envelope_id,
            recipient_id=recipient_id,
            new_recipient_id=new_recipient_id,
        )
    )

    request = route.calls.last.request
    assert request.url.path == f"/envelope/{envelope_id}/change-recipient"
    assert json.loads(request.content.decode("utf-8")) == {
        "recipientId": recipient_id,
        "newRecipientId": new_recipient_id,
    }


@pytest.mark.asyncio
async def test_change_envelope_recipient_async(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    recipient_id = str(uuid.uuid4())
    new_recipient_id = str(uuid.uuid4())
    url = url_builder.change_envelope_recipient_url(envelope_id)
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": envelope_id,
                "status": "created",
                "documents": [],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )

    response = await client.change_envelope_recipient_async(
        ChangeEnvelopeRecipientParams(
            envelope_id=envelope_id,
            recipient_id=recipient_id,
            new_recipient_id=new_recipient_id,
        )
    )

    assert isinstance(response, dict)
    assert response.get("id") == envelope_id
    assert response.get("status") == "created"
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "recipientId": recipient_id,
        "newRecipientId": new_recipient_id,
    }


def test_create_envelope_sends_branding_request_text_and_viewers(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    branding_id = str(uuid.uuid4())
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "created",
                "brandingId": branding_id,
                "requestSubject": "Please sign {{documentName}}",
                "requestNote": "Hi {{recipientName}},\nplease sign.",
                "viewers": [
                    {
                        "email": "viewer@example.com",
                        "name": "Vera Viewer",
                        "previewLink": "https://example.com/preview",
                    }
                ],
                "documents": [
                    {
                        "sourceDocumentId": source_doc_id,
                        "recipients": [
                            {
                                "recipientId": str(uuid.uuid4()),
                                "email": "anna@example.com",
                                "status": "pending",
                                "requestSubject": "Anna, please sign",
                                "requestNote": "A note for Anna.",
                                "fields": [],
                            }
                        ],
                        "status": "pending",
                    }
                ],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateEnvelopeParams(
        requester_name="John Doe",
        branding_id=branding_id,
        request_subject="Please sign {{documentName}}",
        request_note="Hi {{recipientName}},\nplease sign.",
        viewers=[EnvelopeViewer(email="viewer@example.com", name="Vera Viewer")],
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Employment Agreement",
                recipients=[
                    EnvelopeRecipient(
                        email="anna@example.com",
                        name="Anna Smith",
                        request_subject="Anna, please sign",
                        request_note="A note for Anna.",
                    )
                ],
            )
        ],
    )

    response = client.create_envelope(params)

    assert response.get("branding_id") == branding_id
    assert response.get("request_subject") == "Please sign {{documentName}}"
    assert response.get("request_note") == "Hi {{recipientName}},\nplease sign."
    viewers = response.get("viewers", [])
    assert len(viewers) == 1
    assert viewers[0].get("email") == "viewer@example.com"
    assert viewers[0].get("name") == "Vera Viewer"
    assert viewers[0].get("preview_link") == "https://example.com/preview"
    recipient = response.get("documents", [])[0].get("recipients", [])[0]
    assert recipient.get("request_subject") == "Anna, please sign"
    assert recipient.get("request_note") == "A note for Anna."
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body == {
        "requesterName": "John Doe",
        "brandingId": branding_id,
        "requestSubject": "Please sign {{documentName}}",
        "requestNote": "Hi {{recipientName}},\nplease sign.",
        "viewers": [{"email": "viewer@example.com", "name": "Vera Viewer"}],
        "documents": [
            {
                "sourceDocumentId": source_doc_id,
                "name": "Employment Agreement",
                "recipients": [
                    {
                        "email": "anna@example.com",
                        "name": "Anna Smith",
                        "requestSubject": "Anna, please sign",
                        "requestNote": "A note for Anna.",
                    }
                ],
            }
        ],
    }


def test_create_envelope_leaves_out_branding_fields_by_default(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={"id": str(uuid.uuid4()), "status": "created", "documents": []},
        )
    )
    params = CreateEnvelopeParams(
        requester_name="John Doe",
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Employment Agreement",
                recipients=[EnvelopeRecipient(email="anna@example.com", name="Anna")],
            )
        ],
    )

    response = client.create_envelope(params)

    assert response.get("branding_id") is None
    assert response.get("viewers") is None
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert set(request_body.keys()) == {"requesterName", "documents"}
    assert set(request_body["documents"][0]["recipients"][0].keys()) == {
        "email",
        "name",
    }


@pytest.mark.parametrize("branding_id", [None, "some-branding-id"])
def test_create_envelope_no_branding_sends_null_branding_id(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
    branding_id: Union[str, None],
) -> None:
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={"id": str(uuid.uuid4()), "status": "created", "documents": []},
        )
    )
    params = CreateEnvelopeParams(
        requester_name="John Doe",
        branding_id=branding_id,
        no_branding=True,
        documents=[],
    )

    client.create_envelope(params)

    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body == {
        "requesterName": "John Doe",
        "documents": [],
        "brandingId": None,
    }


def test_create_branding_sends_multipart_with_logo_and_fields(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    url = url_builder.branding_url()
    route = respx_mock.post(url)
    response_json = {
        "id": branding_id,
        "name": "Acme",
        "isDefault": False,
        "logoUrl": "https://api.pdfgate.com/branding/logo/abc.png",
        "logoWidth": 240,
        "logoHeight": 60,
        "primaryColor": "#0055d4",
        "metadata": {"source": "unit-test"},
        "createdAt": datetime.now().isoformat(),
    }
    route.mock(return_value=httpx.Response(201, json=response_json))

    response = client.create_branding(
        CreateBrandingParams(
            name="Acme",
            logo=FileParam(name="logo.png", data=b"fake-png-bytes"),
            primary_color="#0055d4",
            is_default=False,
            metadata={"source": "unit-test"},
        )
    )

    assert isinstance(response, dict)
    assert response.get("id") == branding_id
    assert response.get("name") == "Acme"
    assert response.get("is_default") is False
    assert response.get("logo_url") == response_json["logoUrl"]
    assert response.get("logo_width") == 240
    assert response.get("logo_height") == 60
    assert response.get("primary_color") == "#0055d4"
    assert response.get("metadata") == {"source": "unit-test"}
    assert response.get("created_at") == response_json["createdAt"]
    request = route.calls.last.request
    assert request.method == "POST"
    assert request.url.path == "/branding"
    assert request.headers["content-type"].startswith("multipart/form-data")
    request_body = request.content
    assert b'name="logo"; filename="logo.png"' in request_body
    assert b"Content-Type: image/png" in request_body
    assert b"fake-png-bytes" in request_body
    assert b'name="name"\r\n\r\nAcme\r\n' in request_body
    assert b'name="primaryColor"\r\n\r\n#0055d4\r\n' in request_body
    assert b'name="isDefault"\r\n\r\nfalse\r\n' in request_body
    assert b'name="metadata"\r\n\r\n{"source": "unit-test"}\r\n' in request_body


def test_create_branding_sends_only_the_given_fields(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.branding_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201, json={"id": str(uuid.uuid4()), "name": "Acme", "isDefault": True}
        )
    )

    response = client.create_branding(
        CreateBrandingParams(
            name="Acme",
            logo=FileParam(name="logo.jpg", data=b"fake-jpg-bytes"),
            is_default=True,
        )
    )

    assert response.get("is_default") is True
    assert response.get("primary_color") is None
    request_body = route.calls.last.request.content
    assert b'name="logo"; filename="logo.jpg"' in request_body
    assert b"Content-Type: image/jpeg" in request_body
    assert b'name="isDefault"\r\n\r\ntrue\r\n' in request_body
    assert b'name="primaryColor"' not in request_body
    assert b'name="metadata"' not in request_body


def test_list_brandings_returns_brandings(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    url = url_builder.list_brandings_url()
    route = respx_mock.get(url)
    route.mock(
        return_value=httpx.Response(
            200,
            json={
                "brandings": [
                    {
                        "id": branding_id,
                        "name": "Acme",
                        "isDefault": True,
                        "logoUrl": "https://api.pdfgate.com/branding/logo/abc.png",
                        "logoWidth": 240,
                        "logoHeight": 60,
                    }
                ]
            },
        )
    )

    response = client.list_brandings()

    brandings = response.get("brandings", [])
    assert len(brandings) == 1
    assert brandings[0].get("id") == branding_id
    assert brandings[0].get("is_default") is True
    assert brandings[0].get("logo_width") == 240
    request = route.calls.last.request
    assert request.method == "GET"
    assert request.url.path == "/brandings"
    assert request.content == b""


def test_get_branding_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    url = url_builder.get_branding_url(branding_id)
    route = respx_mock.get(url)
    route.mock(
        return_value=httpx.Response(
            200,
            json={
                "id": branding_id,
                "name": "Acme",
                "isDefault": False,
                "logoUrl": "https://api.pdfgate.com/branding/logo/abc.png",
            },
        )
    )

    response = client.get_branding(GetBrandingParams(branding_id=branding_id))

    assert response.get("id") == branding_id
    assert response.get("logo_url") == "https://api.pdfgate.com/branding/logo/abc.png"
    request = route.calls.last.request
    assert request.method == "GET"
    assert request.url.path == f"/branding/{branding_id}"


def test_update_branding_sends_json_patch_without_branding_id_in_body(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    url = url_builder.get_branding_url(branding_id)
    route = respx_mock.patch(url)
    response_json = {
        "id": branding_id,
        "name": "Acme Renamed",
        "isDefault": True,
        "primaryColor": "#1a1a1a",
        "metadata": {"team": "legal"},
        "updatedAt": datetime.now().isoformat(),
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.update_branding(
        UpdateBrandingParams(
            branding_id=branding_id,
            name="Acme Renamed",
            primary_color="#1a1a1a",
            is_default=True,
            metadata={"team": "legal"},
        )
    )

    assert response.get("name") == "Acme Renamed"
    assert response.get("updated_at") == response_json["updatedAt"]
    request = route.calls.last.request
    assert request.method == "PATCH"
    assert request.url.path == f"/branding/{branding_id}"
    assert request.headers["content-type"] == "application/json"
    assert json.loads(request.content.decode("utf-8")) == {
        "name": "Acme Renamed",
        "primaryColor": "#1a1a1a",
        "isDefault": True,
        "metadata": {"team": "legal"},
    }


def test_update_branding_sends_empty_color_and_false_default_in_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    url = url_builder.get_branding_url(branding_id)
    route = respx_mock.patch(url)
    route.mock(
        return_value=httpx.Response(
            200, json={"id": branding_id, "name": "Acme", "isDefault": False}
        )
    )

    response = client.update_branding(
        UpdateBrandingParams(
            branding_id=branding_id, primary_color="", is_default=False
        )
    )

    assert response.get("primary_color") is None
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "primaryColor": "",
        "isDefault": False,
    }


def test_update_branding_sends_multipart_when_logo_is_present(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    url = url_builder.get_branding_url(branding_id)
    route = respx_mock.patch(url)
    route.mock(
        return_value=httpx.Response(
            200,
            json={
                "id": branding_id,
                "name": "Acme",
                "isDefault": False,
                "logoWidth": 120,
                "logoHeight": 120,
            },
        )
    )

    response = client.update_branding(
        UpdateBrandingParams(
            branding_id=branding_id,
            logo=FileParam(name="square.png", data=b"new-png-bytes"),
            primary_color="",
            is_default=True,
            metadata={"team": "legal"},
        )
    )

    assert response.get("logo_width") == 120
    assert response.get("logo_height") == 120
    request = route.calls.last.request
    assert request.method == "PATCH"
    assert request.url.path == f"/branding/{branding_id}"
    assert request.headers["content-type"].startswith("multipart/form-data")
    request_body = request.content
    assert b'name="logo"; filename="square.png"' in request_body
    assert b"Content-Type: image/png" in request_body
    assert b"new-png-bytes" in request_body
    assert b'name="primaryColor"\r\n\r\n\r\n--' in request_body
    assert b'name="isDefault"\r\n\r\ntrue\r\n' in request_body
    assert b'name="metadata"\r\n\r\n{"team": "legal"}\r\n' in request_body
    assert b'name="name"' not in request_body
    assert b'name="brandingId"' not in request_body


def test_delete_branding_sends_delete_request_without_body(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    url = url_builder.get_branding_url(branding_id)
    route = respx_mock.delete(url)
    route.mock(return_value=httpx.Response(204))

    client.delete_branding(DeleteBrandingParams(branding_id=branding_id))

    assert route.called
    request = route.calls.last.request
    assert request.method == "DELETE"
    assert request.url.path == f"/branding/{branding_id}"
    assert request.content == b""


@pytest.mark.asyncio
async def test_branding_async_methods(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    branding_id = str(uuid.uuid4())
    branding_json = {"id": branding_id, "name": "Acme", "isDefault": False}
    create_route = respx_mock.post(url_builder.branding_url())
    create_route.mock(return_value=httpx.Response(201, json=branding_json))
    list_route = respx_mock.get(url_builder.list_brandings_url())
    list_route.mock(
        return_value=httpx.Response(200, json={"brandings": [branding_json]})
    )
    get_route = respx_mock.get(url_builder.get_branding_url(branding_id))
    get_route.mock(return_value=httpx.Response(200, json=branding_json))
    update_route = respx_mock.patch(url_builder.get_branding_url(branding_id))
    update_route.mock(return_value=httpx.Response(200, json=branding_json))
    delete_route = respx_mock.delete(url_builder.get_branding_url(branding_id))
    delete_route.mock(return_value=httpx.Response(204))

    created = await client.create_branding_async(
        CreateBrandingParams(
            name="Acme", logo=FileParam(name="logo.png", data=b"fake-png-bytes")
        )
    )
    listed = await client.list_brandings_async()
    fetched = await client.get_branding_async(
        GetBrandingParams(branding_id=branding_id)
    )
    updated = await client.update_branding_async(
        UpdateBrandingParams(branding_id=branding_id, primary_color="")
    )
    await client.delete_branding_async(DeleteBrandingParams(branding_id=branding_id))

    assert created.get("id") == branding_id
    assert created.get("is_default") is False
    assert (
        b'name="logo"; filename="logo.png"' in create_route.calls.last.request.content
    )
    assert listed.get("brandings", [])[0].get("id") == branding_id
    assert fetched.get("id") == branding_id
    assert updated.get("id") == branding_id
    assert json.loads(update_route.calls.last.request.content.decode("utf-8")) == {
        "primaryColor": ""
    }
    assert delete_route.called


@pytest.mark.asyncio
async def test_create_envelope_async_sends_no_branding_and_viewers(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "created",
                "documents": [],
                "viewers": [{"email": "viewer@example.com", "name": "Vera Viewer"}],
            },
        )
    )

    response = await client.create_envelope_async(
        CreateEnvelopeParams(
            requester_name="John Doe",
            no_branding=True,
            viewers=[EnvelopeViewer(email="viewer@example.com", name="Vera Viewer")],
            documents=[],
        )
    )

    assert response.get("viewers", [])[0].get("email") == "viewer@example.com"
    assert response.get("viewers", [])[0].get("preview_link") is None
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "requesterName": "John Doe",
        "documents": [],
        "viewers": [{"email": "viewer@example.com", "name": "Vera Viewer"}],
        "brandingId": None,
    }


SIGNING_TEMPLATE_JSON = {
    "id": "tpl_123",
    "name": "Employment contract",
    "version": 2,
    "documents": [
        {
            "documentId": "tdoc_123",
            "name": "Contract",
            "roles": [
                {
                    "name": "employee",
                    "fields": [
                        {
                            "name": "employee_name",
                            "type": "text",
                            "required": True,
                            "page": 1,
                            "maxLength": 80,
                            "disabled": False,
                        },
                        {
                            "name": "start_date",
                            "type": "date",
                            "required": True,
                            "page": 1,
                            "format": "dd/mm/yyyy",
                            "autoFill": False,
                            "disabled": False,
                        },
                        {
                            "name": "contract_type",
                            "type": "radio",
                            "required": False,
                            "options": [
                                {
                                    "label": "Full time",
                                    "value": "full",
                                    "page": 1,
                                    "buttonValue": "full_time",
                                }
                            ],
                        },
                    ],
                },
                {
                    "name": "manager",
                    "fields": [
                        {
                            "name": "manager_signature",
                            "type": "signature",
                            "required": True,
                            "page": 2,
                        }
                    ],
                },
            ],
        }
    ],
    "metadata": {"department": "hr"},
    "createdAt": "2026-01-01T00:00:00.000Z",
    "updatedAt": "2026-01-02T00:00:00.000Z",
}


def test_create_signing_template_posts_name_documents_and_metadata(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.signing_template_url()
    route = respx_mock.post(url)
    route.mock(return_value=httpx.Response(201, json=SIGNING_TEMPLATE_JSON))

    response = client.create_signing_template(
        CreateSigningTemplateParams(
            name="Employment contract",
            documents=[
                SigningTemplateDocument(source_document_id="doc_123", name="Contract")
            ],
            metadata={"department": "hr"},
        )
    )

    assert isinstance(response, dict)
    assert response.get("id") == "tpl_123"
    assert response.get("name") == "Employment contract"
    assert response.get("version") == 2
    assert response.get("metadata") == {"department": "hr"}
    assert response.get("created_at") == "2026-01-01T00:00:00.000Z"
    assert response.get("updated_at") == "2026-01-02T00:00:00.000Z"
    documents = response.get("documents", [])
    assert len(documents) == 1
    assert documents[0].get("document_id") == "tdoc_123"
    assert documents[0].get("name") == "Contract"
    roles = documents[0].get("roles", [])
    assert [role.get("name") for role in roles] == ["employee", "manager"]
    employee_fields = roles[0].get("fields", [])
    assert employee_fields[0] == {
        "name": "employee_name",
        "type": "text",
        "required": True,
        "page": 1,
        "max_length": 80,
        "disabled": False,
    }
    assert employee_fields[1].get("format") == "dd/mm/yyyy"
    assert employee_fields[1].get("auto_fill") is False
    assert employee_fields[2].get("options") == [
        {"label": "Full time", "value": "full", "page": 1, "button_value": "full_time"}
    ]
    assert roles[1].get("fields", [])[0].get("type") == "signature"
    request = route.calls.last.request
    assert request.method == "POST"
    assert request.url.path == "/signing-template"
    assert request.headers["content-type"] == "application/json"
    assert json.loads(request.content.decode("utf-8")) == {
        "name": "Employment contract",
        "documents": [{"sourceDocumentId": "doc_123", "name": "Contract"}],
        "metadata": {"department": "hr"},
    }


def test_create_signing_template_leaves_out_metadata_when_not_given(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.signing_template_url()
    route = respx_mock.post(url)
    route.mock(return_value=httpx.Response(201, json=SIGNING_TEMPLATE_JSON))

    client.create_signing_template(
        CreateSigningTemplateParams(
            name="Employment contract",
            documents=[
                SigningTemplateDocument(source_document_id="doc_123", name="Contract"),
                SigningTemplateDocument(source_document_id="doc_456", name="Annex"),
            ],
        )
    )

    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "name": "Employment contract",
        "documents": [
            {"sourceDocumentId": "doc_123", "name": "Contract"},
            {"sourceDocumentId": "doc_456", "name": "Annex"},
        ],
    }


def test_list_signing_templates_sends_no_query_string_without_params(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.list_signing_templates_url()
    route = respx_mock.get(url)
    route.mock(
        return_value=httpx.Response(
            200,
            json={
                "signingTemplates": [SIGNING_TEMPLATE_JSON],
                "pagination": {
                    "page": 1,
                    "limit": 20,
                    "totalRecords": 1,
                    "totalPages": 1,
                },
            },
        )
    )

    response = client.list_signing_templates()

    signing_templates = response.get("signing_templates", [])
    assert len(signing_templates) == 1
    assert signing_templates[0].get("id") == "tpl_123"
    assert signing_templates[0].get("documents", [])[0].get("document_id") == "tdoc_123"
    assert response.get("pagination") == {
        "page": 1,
        "limit": 20,
        "total_records": 1,
        "total_pages": 1,
    }
    request = route.calls.last.request
    assert request.method == "GET"
    assert request.url.path == "/signing-templates"
    assert request.url.query == b""
    assert request.content == b""


@pytest.mark.parametrize(
    "params, expected_query",
    [
        (ListSigningTemplatesParams(), b""),
        (ListSigningTemplatesParams(page=3), b"page=3"),
        (ListSigningTemplatesParams(limit=5), b"limit=5"),
        (ListSigningTemplatesParams(page=2, limit=50), b"page=2&limit=50"),
    ],
)
def test_list_signing_templates_sends_page_and_limit_as_query_params(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
    params: ListSigningTemplatesParams,
    expected_query: bytes,
) -> None:
    url = url_builder.list_signing_templates_url()
    route = respx_mock.get(url)
    route.mock(
        return_value=httpx.Response(
            200,
            json={
                "signingTemplates": [],
                "pagination": {
                    "page": 1,
                    "limit": 20,
                    "totalRecords": 0,
                    "totalPages": 0,
                },
            },
        )
    )

    response = client.list_signing_templates(params)

    assert response.get("signing_templates") == []
    request = route.calls.last.request
    assert request.method == "GET"
    assert request.url.path == "/signing-templates"
    assert request.url.query == expected_query


def test_get_signing_template_parses_a_template_without_version_and_updated_at(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.get_signing_template_url("tpl_123")
    route = respx_mock.get(url)
    response_json = {
        key: value
        for key, value in SIGNING_TEMPLATE_JSON.items()
        if key not in ("version", "updatedAt", "metadata")
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.get_signing_template(
        GetSigningTemplateParams(signing_template_id="tpl_123")
    )

    assert response.get("id") == "tpl_123"
    assert response.get("name") == "Employment contract"
    assert "version" not in response
    assert "updated_at" not in response
    assert "metadata" not in response
    assert response.get("created_at") == "2026-01-01T00:00:00.000Z"
    roles = response.get("documents", [])[0].get("roles", [])
    assert roles[1].get("fields", [])[0].get("type") == "signature"
    request = route.calls.last.request
    assert request.method == "GET"
    assert request.url.path == "/signing-template/tpl_123"
    assert request.content == b""


@pytest.mark.parametrize(
    "params, expected_body",
    [
        (
            UpdateSigningTemplateParams(
                signing_template_id="tpl_123", name="Employment contract 2026"
            ),
            {"name": "Employment contract 2026"},
        ),
        (
            UpdateSigningTemplateParams(
                signing_template_id="tpl_123",
                metadata={"department": "hr", "year": "2026"},
            ),
            {"metadata": {"department": "hr", "year": "2026"}},
        ),
        (
            UpdateSigningTemplateParams(
                signing_template_id="tpl_123",
                documents=[
                    SigningTemplateDocument(
                        source_document_id="doc_456", name="Contract"
                    )
                ],
            ),
            {"documents": [{"sourceDocumentId": "doc_456", "name": "Contract"}]},
        ),
        (UpdateSigningTemplateParams(signing_template_id="tpl_123"), {}),
    ],
)
def test_update_signing_template_sends_patch_with_only_the_given_fields(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
    params: UpdateSigningTemplateParams,
    expected_body: dict[str, Any],
) -> None:
    url = url_builder.get_signing_template_url("tpl_123")
    route = respx_mock.patch(url)
    route.mock(return_value=httpx.Response(200, json=SIGNING_TEMPLATE_JSON))

    response = client.update_signing_template(params)

    assert response.get("id") == "tpl_123"
    assert response.get("updated_at") == "2026-01-02T00:00:00.000Z"
    request = route.calls.last.request
    assert request.method == "PATCH"
    assert request.url.path == "/signing-template/tpl_123"
    assert request.headers["content-type"] == "application/json"
    request_body = json.loads(request.content.decode("utf-8"))
    assert request_body == expected_body
    assert "signingTemplateId" not in request_body


def test_delete_signing_template_sends_delete_request_without_body(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.get_signing_template_url("tpl_123")
    route = respx_mock.delete(url)
    route.mock(return_value=httpx.Response(204))

    client.delete_signing_template(
        DeleteSigningTemplateParams(signing_template_id="tpl_123")
    )

    assert route.called
    request = route.calls.last.request
    assert request.method == "DELETE"
    assert request.url.path == "/signing-template/tpl_123"
    assert request.content == b""


def test_create_signing_template_envelope_posts_without_template_id_in_body(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.signing_template_envelope_url("tpl_123")
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": "env_123",
                "status": "created",
                "template": {"id": "tpl_123", "version": 2},
                "documents": [
                    {
                        "sourceDocumentId": "edoc_123",
                        "recipients": [
                            {
                                "recipientId": "rec_456",
                                "email": "anna@example.com",
                                "status": "pending",
                                "signingOrder": 1,
                                "fields": [],
                            }
                        ],
                        "status": "pending",
                    }
                ],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )

    response = client.create_signing_template_envelope(
        CreateSigningTemplateEnvelopeParams(
            signing_template_id="tpl_123",
            requester_name="John Doe",
            request_subject="Please sign {{documentName}}",
            request_note="Hi {{recipientName}},\nplease sign.",
            expires_in_days=30,
            branding_id="brand_123",
            viewers=[EnvelopeViewer(email="vera@example.com", name="Vera Viewer")],
            metadata={"customer": "cus_123"},
            documents=[
                SigningTemplateEnvelopeDocument(
                    document_id="tdoc_123",
                    name="Contract for Anna",
                    recipients=[
                        SigningTemplateEnvelopeRecipient(
                            role="employee",
                            email="anna@example.com",
                            name="Anna Smith",
                            signing_order=1,
                            embedded=True,
                            reminder_interval_days=3,
                            reminder_attempts=2,
                            request_subject="Anna, please sign",
                            request_note="A note for Anna.",
                        ),
                        SigningTemplateEnvelopeRecipient(
                            role="manager",
                            recipient_id="rec_123",
                            signing_order=2,
                            auto_sign=True,
                            send_signed_copy=False,
                        ),
                    ],
                )
            ],
        )
    )

    assert response.get("id") == "env_123"
    assert response.get("status") == "created"
    assert response.get("template") == {"id": "tpl_123", "version": 2}
    documents = response.get("documents", [])
    assert documents[0].get("source_document_id") == "edoc_123"
    request = route.calls.last.request
    assert request.method == "POST"
    assert request.url.path == "/signing-template/tpl_123/envelope"
    assert request.headers["content-type"] == "application/json"
    request_body = json.loads(request.content.decode("utf-8"))
    assert request_body == {
        "requesterName": "John Doe",
        "requestSubject": "Please sign {{documentName}}",
        "requestNote": "Hi {{recipientName}},\nplease sign.",
        "expiresInDays": 30,
        "brandingId": "brand_123",
        "viewers": [{"email": "vera@example.com", "name": "Vera Viewer"}],
        "metadata": {"customer": "cus_123"},
        "documents": [
            {
                "documentId": "tdoc_123",
                "name": "Contract for Anna",
                "recipients": [
                    {
                        "role": "employee",
                        "email": "anna@example.com",
                        "name": "Anna Smith",
                        "signingOrder": 1,
                        "embedded": True,
                        "reminderIntervalDays": 3,
                        "reminderAttempts": 2,
                        "requestSubject": "Anna, please sign",
                        "requestNote": "A note for Anna.",
                    },
                    {
                        "role": "manager",
                        "recipientId": "rec_123",
                        "signingOrder": 2,
                        "autoSign": True,
                        "sendSignedCopy": False,
                    },
                ],
            }
        ],
    }
    assert "signingTemplateId" not in request_body
    assert "id" not in request_body


def test_create_signing_template_envelope_leaves_out_optional_fields_by_default(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.signing_template_envelope_url("tpl_123")
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201, json={"id": "env_123", "status": "created", "documents": []}
        )
    )

    client.create_signing_template_envelope(
        CreateSigningTemplateEnvelopeParams(
            signing_template_id="tpl_123",
            requester_name="John Doe",
            documents=[
                SigningTemplateEnvelopeDocument(
                    document_id="tdoc_123",
                    recipients=[
                        SigningTemplateEnvelopeRecipient(
                            role="employee", recipient_id="rec_123"
                        )
                    ],
                )
            ],
        )
    )

    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "requesterName": "John Doe",
        "documents": [
            {
                "documentId": "tdoc_123",
                "recipients": [{"role": "employee", "recipientId": "rec_123"}],
            }
        ],
    }


@pytest.mark.parametrize("branding_id", [None, "some-branding-id"])
def test_create_signing_template_envelope_no_branding_sends_null_branding_id(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
    branding_id: Union[str, None],
) -> None:
    url = url_builder.signing_template_envelope_url("tpl_123")
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201, json={"id": "env_123", "status": "created", "documents": []}
        )
    )

    client.create_signing_template_envelope(
        CreateSigningTemplateEnvelopeParams(
            signing_template_id="tpl_123",
            requester_name="John Doe",
            branding_id=branding_id,
            no_branding=True,
            documents=[
                SigningTemplateEnvelopeDocument(
                    document_id="tdoc_123",
                    recipients=[
                        SigningTemplateEnvelopeRecipient(
                            role="employee", recipient_id="rec_123"
                        )
                    ],
                )
            ],
        )
    )

    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "requesterName": "John Doe",
        "documents": [
            {
                "documentId": "tdoc_123",
                "recipients": [{"role": "employee", "recipientId": "rec_123"}],
            }
        ],
        "brandingId": None,
    }


def test_envelope_not_created_from_a_signing_template_has_no_template(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.get_envelope_url("env_123")
    respx_mock.get(url).mock(
        return_value=httpx.Response(
            200, json={"id": "env_123", "status": "created", "documents": []}
        )
    )

    response = client.get_envelope(GetEnvelopeParams(envelope_id="env_123"))

    assert "template" not in response
    assert response.get("template") is None


def test_get_envelope_parses_the_template_of_the_envelope(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.get_envelope_url("env_123")
    respx_mock.get(url).mock(
        return_value=httpx.Response(
            200,
            json={
                "id": "env_123",
                "status": "in_progress",
                "documents": [],
                "template": {"id": "tpl_123", "version": 3},
            },
        )
    )

    response = client.get_envelope(GetEnvelopeParams(envelope_id="env_123"))

    template = response.get("template", {})
    assert template.get("id") == "tpl_123"
    assert template.get("version") == 3


@pytest.mark.asyncio
async def test_signing_template_async_methods(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    create_route = respx_mock.post(url_builder.signing_template_url())
    create_route.mock(return_value=httpx.Response(201, json=SIGNING_TEMPLATE_JSON))
    list_route = respx_mock.get(url_builder.list_signing_templates_url())
    list_route.mock(
        return_value=httpx.Response(
            200,
            json={
                "signingTemplates": [SIGNING_TEMPLATE_JSON],
                "pagination": {
                    "page": 2,
                    "limit": 1,
                    "totalRecords": 2,
                    "totalPages": 2,
                },
            },
        )
    )
    get_route = respx_mock.get(url_builder.get_signing_template_url("tpl_123"))
    get_route.mock(return_value=httpx.Response(200, json=SIGNING_TEMPLATE_JSON))
    update_route = respx_mock.patch(url_builder.get_signing_template_url("tpl_123"))
    update_route.mock(return_value=httpx.Response(200, json=SIGNING_TEMPLATE_JSON))
    delete_route = respx_mock.delete(url_builder.get_signing_template_url("tpl_123"))
    delete_route.mock(return_value=httpx.Response(204))
    envelope_route = respx_mock.post(
        url_builder.signing_template_envelope_url("tpl_123")
    )
    envelope_route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": "env_123",
                "status": "created",
                "documents": [],
                "template": {"id": "tpl_123", "version": 2},
            },
        )
    )

    created = await client.create_signing_template_async(
        CreateSigningTemplateParams(
            name="Employment contract",
            documents=[
                SigningTemplateDocument(source_document_id="doc_123", name="Contract")
            ],
        )
    )
    listed_all = await client.list_signing_templates_async()
    query_without_params = list_route.calls.last.request.url.query
    listed = await client.list_signing_templates_async(
        ListSigningTemplatesParams(page=2, limit=1)
    )
    fetched = await client.get_signing_template_async(
        GetSigningTemplateParams(signing_template_id="tpl_123")
    )
    updated = await client.update_signing_template_async(
        UpdateSigningTemplateParams(
            signing_template_id="tpl_123", name="Employment contract 2026"
        )
    )
    envelope = await client.create_signing_template_envelope_async(
        CreateSigningTemplateEnvelopeParams(
            signing_template_id="tpl_123",
            requester_name="John Doe",
            no_branding=True,
            documents=[
                SigningTemplateEnvelopeDocument(
                    document_id="tdoc_123",
                    recipients=[
                        SigningTemplateEnvelopeRecipient(
                            role="employee", recipient_id="rec_123"
                        )
                    ],
                )
            ],
        )
    )
    await client.delete_signing_template_async(
        DeleteSigningTemplateParams(signing_template_id="tpl_123")
    )

    assert created.get("id") == "tpl_123"
    assert json.loads(create_route.calls.last.request.content.decode("utf-8")) == {
        "name": "Employment contract",
        "documents": [{"sourceDocumentId": "doc_123", "name": "Contract"}],
    }
    assert listed_all.get("signing_templates", [])[0].get("id") == "tpl_123"
    assert query_without_params == b""
    assert listed.get("pagination", {}).get("total_records") == 2
    assert list_route.calls.last.request.url.query == b"page=2&limit=1"
    assert fetched.get("version") == 2
    assert updated.get("id") == "tpl_123"
    assert json.loads(update_route.calls.last.request.content.decode("utf-8")) == {
        "name": "Employment contract 2026"
    }
    assert envelope.get("template") == {"id": "tpl_123", "version": 2}
    assert json.loads(envelope_route.calls.last.request.content.decode("utf-8")) == {
        "requesterName": "John Doe",
        "documents": [
            {
                "documentId": "tdoc_123",
                "recipients": [{"role": "employee", "recipientId": "rec_123"}],
            }
        ],
        "brandingId": None,
    }
    assert delete_route.called
    assert delete_route.calls.last.request.content == b""


def test_create_recipient_sends_correct_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    recipient_id = str(uuid.uuid4())
    url = url_builder.recipient_url()
    route = respx_mock.post(url)
    response_json = {
        "id": recipient_id,
        "email": "anna@example.com",
        "name": "Anna Smith",
        "metadata": {"customerId": "cus_123"},
        "createdAt": datetime.now().isoformat(),
    }
    route.mock(return_value=httpx.Response(201, json=response_json))

    response = client.create_recipient(
        CreateRecipientParams(
            email="Anna@Example.com",
            name="Anna Smith",
            metadata={"customerId": "cus_123"},
        )
    )

    assert isinstance(response, dict)
    assert response.get("id") == recipient_id
    assert response.get("email") == "anna@example.com"
    assert response.get("created_at") == response_json["createdAt"]
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "email": "Anna@Example.com",
        "name": "Anna Smith",
        "metadata": {"customerId": "cus_123"},
    }


def test_list_recipients_sends_email_query_param(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.list_recipients_url()
    route = respx_mock.get(url)
    response_json = {
        "recipients": [
            {
                "id": str(uuid.uuid4()),
                "email": "anna@example.com",
                "name": "Anna Smith",
                "createdAt": datetime.now().isoformat(),
                "lastUsedAt": datetime.now().isoformat(),
            }
        ]
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.list_recipients(ListRecipientsParams(email="anna@example.com"))

    assert isinstance(response, dict)
    recipients = response.get("recipients", [])
    assert len(recipients) == 1
    assert recipients[0].get("email") == "anna@example.com"
    assert recipients[0].get("last_used_at") is not None
    request = route.calls.last.request
    assert request.url.params.get("email") == "anna@example.com"


def test_get_recipient_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    recipient_id = str(uuid.uuid4())
    url = url_builder.get_recipient_url(recipient_id)
    route = respx_mock.get(url)
    response_json = {
        "id": recipient_id,
        "email": "anna@example.com",
        "name": "Anna Smith",
        "createdAt": datetime.now().isoformat(),
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.get_recipient(GetRecipientParams(recipient_id=recipient_id))

    assert isinstance(response, dict)
    assert response.get("id") == recipient_id
    assert response.get("email") == "anna@example.com"


def test_update_recipient_sends_patch_without_recipient_id_in_body(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    recipient_id = str(uuid.uuid4())
    url = url_builder.get_recipient_url(recipient_id)
    route = respx_mock.patch(url)
    response_json = {
        "id": recipient_id,
        "email": "anna@example.com",
        "name": "Anna Smith-Jones",
        "createdAt": datetime.now().isoformat(),
        "updatedAt": datetime.now().isoformat(),
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.update_recipient(
        UpdateRecipientParams(recipient_id=recipient_id, name="Anna Smith-Jones")
    )

    assert isinstance(response, dict)
    assert response.get("id") == recipient_id
    assert response.get("name") == "Anna Smith-Jones"
    assert response.get("updated_at") == response_json["updatedAt"]
    assert json.loads(route.calls.last.request.content.decode("utf-8")) == {
        "name": "Anna Smith-Jones"
    }


def test_delete_recipient_sends_delete_request_without_body(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    recipient_id = str(uuid.uuid4())
    url = url_builder.get_recipient_url(recipient_id)
    route = respx_mock.delete(url)
    route.mock(return_value=httpx.Response(204))

    client.delete_recipient(DeleteRecipientParams(recipient_id=recipient_id))

    assert route.called
    assert route.calls.last.request.method == "DELETE"
    assert route.calls.last.request.content == b""


def test_request_recipient_signature_posts_without_body_and_parses_pending(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    recipient_id = str(uuid.uuid4())
    requested_at = datetime.now().isoformat()
    url = url_builder.recipient_signature_request_url(recipient_id)
    route = respx_mock.post(url)
    response_json = {
        "id": recipient_id,
        "email": "anna@example.com",
        "name": "Anna Smith",
        "createdAt": datetime.now().isoformat(),
        "signature": {
            "status": "pending",
            "requestedAt": requested_at,
            "useCount": 0,
        },
    }
    route.mock(return_value=httpx.Response(201, json=response_json))

    response = client.request_recipient_signature(
        RequestRecipientSignatureParams(recipient_id=recipient_id)
    )

    assert route.calls.last.request.method == "POST"
    assert route.calls.last.request.content == b""
    assert response.get("id") == recipient_id
    signature = response.get("signature", {})
    assert signature.get("status") == "pending"
    assert StoredSignatureStatus(signature["status"]) is StoredSignatureStatus.PENDING
    assert signature.get("requested_at") == requested_at
    assert signature.get("use_count") == 0
    assert "image" not in signature


def test_get_recipient_parses_active_stored_signature(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    recipient_id = str(uuid.uuid4())
    requested_at = datetime.now().isoformat()
    enrolled_at = datetime.now().isoformat()
    last_used_at = datetime.now().isoformat()
    url = url_builder.get_recipient_url(recipient_id)
    route = respx_mock.get(url)
    response_json = {
        "id": recipient_id,
        "email": "anna@example.com",
        "createdAt": datetime.now().isoformat(),
        "signature": {
            "status": "active",
            "requestedAt": requested_at,
            "adoptionMethod": "type_signature",
            "enrolledAt": enrolled_at,
            "lastUsedAt": last_used_at,
            "useCount": 2,
            "image": "data:image/png;base64,AAAA",
        },
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.get_recipient(GetRecipientParams(recipient_id=recipient_id))

    signature = response.get("signature", {})
    assert signature.get("status") == "active"
    assert StoredSignatureStatus(signature["status"]) is StoredSignatureStatus.ACTIVE
    assert signature.get("adoption_method") == "type_signature"
    assert (
        SignatureAdoptionMethod(signature["adoption_method"])
        is SignatureAdoptionMethod.TYPE_SIGNATURE
    )
    assert signature.get("requested_at") == requested_at
    assert signature.get("enrolled_at") == enrolled_at
    assert signature.get("last_used_at") == last_used_at
    assert signature.get("use_count") == 2
    assert signature.get("image") == "data:image/png;base64,AAAA"


def test_remove_recipient_signature_sends_delete_and_parses_revoked(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    recipient_id = str(uuid.uuid4())
    revoked_at = datetime.now().isoformat()
    url = url_builder.recipient_signature_url(recipient_id)
    route = respx_mock.delete(url)
    response_json = {
        "id": recipient_id,
        "email": "anna@example.com",
        "createdAt": datetime.now().isoformat(),
        "signature": {
            "status": "revoked",
            "revokedAt": revoked_at,
            "useCount": 2,
        },
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.remove_recipient_signature(
        RemoveRecipientSignatureParams(recipient_id=recipient_id)
    )

    assert route.calls.last.request.method == "DELETE"
    assert route.calls.last.request.content == b""
    assert response.get("id") == recipient_id
    signature = response.get("signature", {})
    assert signature.get("status") == "revoked"
    assert StoredSignatureStatus(signature["status"]) is StoredSignatureStatus.REVOKED
    assert signature.get("revoked_at") == revoked_at
    assert "image" not in signature


def test_create_envelope_sends_auto_sign_and_send_signed_copy(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    recipient_id = str(uuid.uuid4())
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "created",
                "documents": [
                    {
                        "sourceDocumentId": source_doc_id,
                        "recipients": [
                            {
                                "recipientId": recipient_id,
                                "email": "ceo@example.com",
                                "embedded": False,
                                "autoSign": True,
                                "sendSignedCopy": False,
                                "status": "pending",
                                "fields": [],
                            }
                        ],
                        "status": "pending",
                    }
                ],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateEnvelopeParams(
        requester_name="HR",
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Contract",
                recipients=[
                    EnvelopeRecipient(
                        recipient_id=recipient_id,
                        role="ceo",
                        auto_sign=True,
                        send_signed_copy=False,
                    )
                ],
            )
        ],
    )

    response = client.create_envelope(params)

    recipient = response.get("documents", [])[0].get("recipients", [])[0]
    assert recipient.get("auto_sign") is True
    assert recipient.get("send_signed_copy") is False
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    sent_recipient = request_body["documents"][0]["recipients"][0]
    assert sent_recipient.get("recipientId") == recipient_id
    assert sent_recipient.get("autoSign") is True
    assert sent_recipient.get("sendSignedCopy") is False
    assert "email" not in sent_recipient
    assert "name" not in sent_recipient


def test_create_envelope_sends_stored_and_embedded_recipients(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    recipient_id = str(uuid.uuid4())
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "created",
                "documents": [
                    {
                        "sourceDocumentId": source_doc_id,
                        "recipients": [
                            {
                                "recipientId": recipient_id,
                                "email": "anna@example.com",
                                "status": "pending",
                                "fields": [],
                            }
                        ],
                        "status": "pending",
                    }
                ],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateEnvelopeParams(
        requester_name="John Doe",
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Employment Agreement",
                recipients=[
                    EnvelopeRecipient(
                        recipient_id=recipient_id,
                        role="signer",
                        embedded=True,
                    )
                ],
            )
        ],
    )

    response = client.create_envelope(params)

    recipients = response.get("documents", [])[0].get("recipients", [])
    assert recipients[0].get("recipient_id") == recipient_id
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    sent_recipients = request_body["documents"][0]["recipients"]
    assert sent_recipients == [
        {"recipientId": recipient_id, "role": "signer", "embedded": True}
    ]


def test_get_envelope_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    envelope_id = str(uuid.uuid4())
    url = url_builder.get_envelope_url(envelope_id)
    route = respx_mock.get(url)
    response_json = {
        "id": envelope_id,
        "status": "in_progress",
        "documents": [
            {
                "sourceDocumentId": str(uuid.uuid4()),
                "auditLogDocumentId": str(uuid.uuid4()),
                "recipients": [
                    {
                        "email": "anna@example.com",
                        "status": "pending",
                        "fields": [],
                        "signingLink": "https://example.com/sign",
                        "previewLink": "https://example.com/preview",
                    }
                ],
                "status": "pending",
            }
        ],
        "createdAt": datetime.now().isoformat(),
        "metadata": {"customerId": "cus_123", "department": "sales"},
    }
    route.mock(return_value=httpx.Response(200, json=response_json))

    response = client.get_envelope(GetEnvelopeParams(envelope_id=envelope_id))

    assert isinstance(response, dict)
    assert response.get("id") == envelope_id
    assert response.get("status") == "in_progress"
    assert response.get("created_at") == response_json["createdAt"]
    assert response.get("metadata") == {
        "customer_id": "cus_123",
        "department": "sales",
    }
    documents = response.get("documents", [])
    assert len(documents) == 1
    assert documents[0].get("audit_log_document_id") is not None
    recipients = documents[0].get("recipients", [])
    assert len(recipients) == 1
    assert recipients[0].get("signing_link") == "https://example.com/sign"
    assert recipients[0].get("preview_link") == "https://example.com/preview"
    assert route.calls.last.request.content == b""


def test_upload_file_sends_multipart_when_file_is_present(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.upload_file_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "completed",
                "type": "uploaded",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = UploadFileParams(
        file=FileParam.pdf(name="input.pdf", data=b"fake-pdf-bytes"),
        url="https://example.com/will-be-sent-as-form-data",
    )

    response = client.upload_file(params)

    assert isinstance(response, dict)
    assert str(route.calls.last.request.url) == url
    assert route.calls.last.request.headers["content-type"].startswith(
        "multipart/form-data"
    )
    request_body = route.calls.last.request.content
    assert b'name="file"' in request_body
    assert b"input.pdf" in request_body
    assert b'name="url"' in request_body


def test_upload_file_with_url_sends_json_and_default_timeout(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.upload_file_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "completed",
                "type": "uploaded",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    request = client.request_builder.build_upload_file(
        UploadFileParams(url="https://example.com")
    )
    response = client.upload_file(UploadFileParams(url="https://example.com"))

    assert isinstance(response, dict)
    assert request.timeout == Config.DEFAULT_TIMEOUT_SECONDS
    assert str(route.calls.last.request.url) == url
    request_json = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_json.get("url") == "https://example.com"


def test_create_envelope_sends_correct_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    envelope_id = str(uuid.uuid4())
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": envelope_id,
                "status": "created",
                "documents": [
                    {
                        "sourceDocumentId": source_doc_id,
                        "recipients": [
                            {
                                "email": "anna@example.com",
                                "status": "pending",
                                "fields": [],
                            }
                        ],
                        "status": "pending",
                    }
                ],
                "createdAt": datetime.now().isoformat(),
                "metadata": {"customerId": "cus_123"},
            },
        )
    )
    params = CreateEnvelopeParams(
        requester_name="John Doe",
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Employment Agreement",
                recipients=[
                    EnvelopeRecipient(
                        email="anna@example.com",
                        name="Anna Smith",
                        role="signer",
                        reminder_interval_days=3,
                        reminder_attempts=2,
                    )
                ],
            )
        ],
        metadata={"customerId": "cus_123"},
    )

    response = client.create_envelope(params)

    assert isinstance(response, dict)
    assert response.get("id") == envelope_id
    assert response.get("status") == "created"
    assert response.get("created_at") is not None
    assert response.get("metadata") == {"customer_id": "cus_123"}
    documents = response.get("documents", [])
    assert len(documents) == 1
    assert documents[0].get("source_document_id") == source_doc_id

    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("requesterName") == "John Doe"
    assert request_body.get("metadata") == {"customerId": "cus_123"}
    docs = request_body.get("documents", [])
    assert len(docs) == 1
    assert docs[0].get("sourceDocumentId") == source_doc_id
    assert docs[0].get("name") == "Employment Agreement"
    recipients = docs[0].get("recipients", [])
    assert len(recipients) == 1
    assert recipients[0].get("email") == "anna@example.com"
    assert recipients[0].get("name") == "Anna Smith"
    assert recipients[0].get("role") == "signer"
    assert recipients[0].get("reminderIntervalDays") == 3
    assert recipients[0].get("reminderAttempts") == 2


def test_create_envelope_omits_optional_fields(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "created",
                "documents": [],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateEnvelopeParams(
        requester_name="Jane Doe",
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Contract",
                recipients=[EnvelopeRecipient(email="bob@example.com", name="Bob")],
            )
        ],
    )

    client.create_envelope(params)

    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert "metadata" not in request_body
    recipients = request_body["documents"][0]["recipients"]
    assert "role" not in recipients[0]
    assert "reminderIntervalDays" not in recipients[0]
    assert "reminderAttempts" not in recipients[0]
    assert "signingOrder" not in recipients[0]
    assert "autoSign" not in recipients[0]
    assert "sendSignedCopy" not in recipients[0]


def test_create_envelope_sends_signing_order_and_parses_activation(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    activated_at = datetime.now().isoformat()
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "created",
                "documents": [
                    {
                        "sourceDocumentId": source_doc_id,
                        "recipients": [
                            {
                                "email": "anna@example.com",
                                "status": "pending",
                                "signingOrder": 1,
                                "activatedAt": activated_at,
                                "fields": [],
                            },
                            {
                                "email": "bob@example.com",
                                "status": "pending",
                                "signingOrder": 2,
                                "fields": [],
                            },
                        ],
                        "status": "pending",
                    }
                ],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateEnvelopeParams(
        requester_name="John Doe",
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Employment Agreement",
                recipients=[
                    EnvelopeRecipient(
                        email="anna@example.com",
                        name="Anna Smith",
                        signing_order=1,
                    ),
                    EnvelopeRecipient(
                        email="bob@example.com",
                        name="Bob Jones",
                        signing_order=2,
                    ),
                ],
            )
        ],
    )

    response = client.create_envelope(params)

    recipients = response.get("documents", [])[0].get("recipients", [])
    assert recipients[0].get("signing_order") == 1
    assert recipients[0].get("activated_at") == activated_at
    assert recipients[1].get("signing_order") == 2
    assert "activated_at" not in recipients[1]
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    sent_recipients = request_body["documents"][0]["recipients"]
    assert sent_recipients[0].get("signingOrder") == 1
    assert sent_recipients[1].get("signingOrder") == 2


@pytest.mark.asyncio
async def test_create_envelope_async(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    source_doc_id = str(uuid.uuid4())
    envelope_id = str(uuid.uuid4())
    url = url_builder.envelope_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": envelope_id,
                "status": "created",
                "documents": [],
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateEnvelopeParams(
        requester_name="John Doe",
        documents=[
            EnvelopeDocument(
                source_document_id=source_doc_id,
                name="Agreement",
                recipients=[EnvelopeRecipient(email="anna@example.com", name="Anna")],
            )
        ],
    )

    response = await client.create_envelope_async(params)

    assert isinstance(response, dict)
    assert response.get("id") == envelope_id
    assert response.get("status") == "created"


def test_flatten_pdf_forwards_field_names(
    client: PDFGate,
    url_builder: URLBuilder,
    flattened_document_response: FlattenedDocumentResponse,
    document_id: str,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.flatten_pdf_url()
    route = respx_mock.post(url)
    route.mock(return_value=httpx.Response(201, json=flattened_document_response))
    params = FlattenPDFParams(document_id=document_id, field_names=["name", "email"])

    client.flatten_pdf(params)

    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("fieldNames") == ["name", "email"]
    assert request_body.get("jsonResponse") is True


def test_add_form_fields_sends_overrides_and_fields(
    client: PDFGate,
    url_builder: URLBuilder,
    document_id: str,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.add_form_fields_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": str(uuid.uuid4()),
                "status": "completed",
                "type": "document_fields_added",
                "derivedFrom": document_id,
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = AddFormFieldsParams(
        document_id=document_id,
        field_overrides={"full_name": FieldOverride(role="signer", font_size=12)},
        fields=[
            ManualFormField(
                name="signed_on",
                type=DocumentFieldType.DATE,
                page=1,
                x=10,
                y=20,
                width=100,
                height=24,
                font_size=10,
            )
        ],
    )

    response = client.add_form_fields(params)

    assert response.get("derived_from") == document_id
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("jsonResponse") is True
    # Field-override keys must be preserved verbatim (not camelCased),
    # while the override option keys are converted to camelCase.
    assert "full_name" in request_body["fieldOverrides"]
    assert request_body["fieldOverrides"]["full_name"]["fontSize"] == 12
    assert request_body["fieldOverrides"]["full_name"]["role"] == "signer"
    # Manual field inner keys are converted to camelCase.
    assert request_body["fields"][0]["name"] == "signed_on"
    assert request_body["fields"][0]["type"] == "date"
    assert request_body["fields"][0]["fontSize"] == 10


def test_delete_document_sends_delete_request(
    client: PDFGate,
    url_builder: URLBuilder,
    document_id: str,
    respx_mock: respx.MockRouter,
) -> None:
    url = url_builder.get_document_url(document_id)
    route = respx_mock.delete(url)
    route.mock(return_value=httpx.Response(204))

    client.delete_document(DeleteDocumentParams(document_id=document_id))

    assert route.called
    assert route.calls.last.request.method == "DELETE"


def test_create_webhook_sends_config_and_parses_response(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    webhook_id = str(uuid.uuid4())
    url = url_builder.webhook_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": webhook_id,
                "url": "https://example.com/hook",
                "eventTypes": ["envelope.completed"],
                "status": "active",
                "secret": "whsec_abc",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateWebhookParams(
        url="https://example.com/hook",
        event_types=[WebhookEventType.ENVELOPE_COMPLETED],
        description="my hook",
    )

    response = client.create_webhook(params)

    assert response.get("id") == webhook_id
    assert response.get("secret") == "whsec_abc"
    assert response.get("event_types") == ["envelope.completed"]
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("url") == "https://example.com/hook"
    assert request_body.get("eventTypes") == ["envelope.completed"]
    assert request_body.get("description") == "my hook"


def test_create_webhook_accepts_recipient_activated_event(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    webhook_id = str(uuid.uuid4())
    url = url_builder.webhook_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": webhook_id,
                "url": "https://example.com/hook",
                "eventTypes": ["envelope.recipient.activated"],
                "status": "active",
                "secret": "whsec_abc",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateWebhookParams(
        url="https://example.com/hook",
        event_types=[WebhookEventType.ENVELOPE_RECIPIENT_ACTIVATED],
    )

    response = client.create_webhook(params)

    assert response.get("event_types") == ["envelope.recipient.activated"]
    assert (
        WebhookEventType(response.get("event_types", [])[0])
        is WebhookEventType.ENVELOPE_RECIPIENT_ACTIVATED
    )
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("eventTypes") == ["envelope.recipient.activated"]


def test_create_webhook_accepts_recipient_changed_event(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    webhook_id = str(uuid.uuid4())
    url = url_builder.webhook_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": webhook_id,
                "url": "https://example.com/hook",
                "eventTypes": ["envelope.recipient.changed"],
                "status": "active",
                "secret": "whsec_abc",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateWebhookParams(
        url="https://example.com/hook",
        event_types=[WebhookEventType.ENVELOPE_RECIPIENT_CHANGED],
    )

    response = client.create_webhook(params)

    assert response.get("event_types") == ["envelope.recipient.changed"]
    assert (
        WebhookEventType(response.get("event_types", [])[0])
        is WebhookEventType.ENVELOPE_RECIPIENT_CHANGED
    )
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("eventTypes") == ["envelope.recipient.changed"]


def test_create_webhook_accepts_signature_events(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    webhook_id = str(uuid.uuid4())
    url = url_builder.webhook_url()
    route = respx_mock.post(url)
    route.mock(
        return_value=httpx.Response(
            201,
            json={
                "id": webhook_id,
                "url": "https://example.com/hook",
                "eventTypes": [
                    "recipient.signature.enrolled",
                    "recipient.signature.revoked",
                ],
                "status": "active",
                "secret": "whsec_abc",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )
    params = CreateWebhookParams(
        url="https://example.com/hook",
        event_types=[
            WebhookEventType.RECIPIENT_SIGNATURE_ENROLLED,
            WebhookEventType.RECIPIENT_SIGNATURE_REVOKED,
        ],
    )

    response = client.create_webhook(params)

    assert [WebhookEventType(e) for e in response.get("event_types", [])] == [
        WebhookEventType.RECIPIENT_SIGNATURE_ENROLLED,
        WebhookEventType.RECIPIENT_SIGNATURE_REVOKED,
    ]
    request_body = json.loads(route.calls.last.request.content.decode("utf-8"))
    assert request_body.get("eventTypes") == [
        "recipient.signature.enrolled",
        "recipient.signature.revoked",
    ]


def test_get_webhook_returns_json(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    webhook_id = str(uuid.uuid4())
    url = url_builder.get_webhook_url(webhook_id)
    route = respx_mock.get(url)
    route.mock(
        return_value=httpx.Response(
            200,
            json={
                "id": webhook_id,
                "url": "https://example.com/hook",
                "eventTypes": ["envelope.sent"],
                "status": "active",
                "createdAt": datetime.now().isoformat(),
            },
        )
    )

    response = client.get_webhook(GetWebhookParams(webhook_id=webhook_id))

    assert response.get("id") == webhook_id
    assert response.get("status") == "active"
    assert route.calls.last.request.method == "GET"


def test_delete_webhook_sends_delete_request(
    client: PDFGate,
    url_builder: URLBuilder,
    respx_mock: respx.MockRouter,
) -> None:
    webhook_id = str(uuid.uuid4())
    url = url_builder.get_webhook_url(webhook_id)
    route = respx_mock.delete(url)
    route.mock(return_value=httpx.Response(204))

    client.delete_webhook(DeleteWebhookParams(webhook_id=webhook_id))

    assert route.called
    assert route.calls.last.request.method == "DELETE"
