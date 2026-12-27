import base64
import os
import re
from typing import Any, Iterator, cast
import uuid

import pytest
from pdfgate.errors import PDFGateError
from pdfgate.params import (
    CreateBrandingParams,
    CreateEnvelopeParams,
    DeleteBrandingParams,
    DeleteEnvelopeParams,
    EnvelopeDocument,
    EnvelopeRecipient,
    EnvelopeViewer,
    FileParam,
    GeneratePDFParams,
    GetBrandingParams,
    GetEnvelopeParams,
    UpdateBrandingParams,
    VoidEnvelopeParams,
)
from pdfgate.pdfgate import PDFGate

# A 240 x 60 and a 120 x 120 pixel PNG.
LOGO_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAPAAAAA8CAIAAADXHaAKAAAAiUlEQVR42u3SAQkAAAzDsJm88wuajx"
    "GIgtLkHnZIgKHB0GBoMDSGBkODocHQYGgMDYYGQ4OhwdAYGgwNhgZDg6ExNBgaDA2GBkNjaDA0GBoM"
    "DYbG0GBoMDQYGgyNocHQYGgwNIYGQ4OhwdBgaAwNhgZDg6HB0BgaDA2GBkODoTE0GBoMDYYGQ7Ov04"
    "xGEOJpAXQAAAAASUVORK5CYII="
)
NEW_LOGO_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAHgAAAB4CAIAAAC2BqGFAAAArklEQVR42u3QMQEAAAwCIEPYP6sttg"
    "cikHIiCkSLRrRo0YgWjWjRohEtGtGiRSNaNKJFi0a0aESLFo1o0YgWLRrRohEtWjSiRSNatGhEi0a0"
    "aNGIFo1o0aIRLRrRokUjWjSiRYtGtGhEixaNaNGIFi0a0aIRLVo0okUjWrRoRItGtGjRiBaNaNGiES"
    "0a0aJFI1o0okWLRrRoRIsWjWjRiBYtGtGiES1aNKJFI/rfAKziL8Rn5gX8AAAAAElFTkSuQmCC"
)

_ENVELOPE_HTML = """
<html><body style="font-family: Arial, sans-serif; padding: 40px;">
  <h2>Agreement</h2>
  <div style="margin-top: 30px;">
    <label>Signature</label><br />
    <pdfgate-signature-field name="signature" style="width: 200px; height: 200px;"></pdfgate-signature-field>
  </div>
</body></html>
"""

REQUESTER_NAME = "PDFGate Python SDK Acceptance Tests"


@pytest.fixture(scope="module")
def client() -> PDFGate:
    return PDFGate(api_key=os.getenv("PDFGATE_API_KEY", ""))


@pytest.fixture(scope="module")
def envelope_document_id(client: PDFGate) -> str:
    document_response = client.generate_pdf(
        GeneratePDFParams(html=_ENVELOPE_HTML, enable_form_fields=True)
    )
    return cast(str, document_response.get("id"))


@pytest.fixture(scope="module")
def state(client: PDFGate) -> Iterator[dict[str, Any]]:
    # The tests run in the order they are written and share the branding.
    # The branding is never marked as the default, so the account's own default
    # stays as it is. The envelopes are never sent, so no emails are delivered.
    shared: dict[str, Any] = {"branding": None, "envelope_ids": []}

    yield shared

    # Every step is tried, so one failed call leaves nothing else behind.
    for envelope_id in shared["envelope_ids"]:
        try:
            client.void_envelope(
                VoidEnvelopeParams(
                    envelope_id=envelope_id, reason="Acceptance test cleanup"
                )
            )
        except PDFGateError:
            pass
        try:
            client.delete_envelope(DeleteEnvelopeParams(envelope_id=envelope_id))
        except PDFGateError:
            pass
    if shared["branding"] is not None:
        try:
            client.delete_branding(
                DeleteBrandingParams(branding_id=shared["branding"]["id"])
            )
        except PDFGateError:
            pass


def test_create_branding_uploads_the_logo(
    client: PDFGate, state: dict[str, Any]
) -> None:
    branding = client.create_branding(
        CreateBrandingParams(
            name="Python SDK Acceptance",
            logo=FileParam(name="logo.png", data=LOGO_PNG),
            primary_color="#0055d4",
            metadata={"source": "python-sdk-acceptance"},
        )
    )
    state["branding"] = branding

    assert isinstance(branding.get("id"), str)
    assert branding.get("name") == "Python SDK Acceptance"
    assert branding.get("is_default") is False
    assert branding.get("logo_width") == 240
    assert branding.get("logo_height") == 60
    assert branding.get("primary_color") == "#0055d4"
    assert branding.get("metadata") == {"source": "python-sdk-acceptance"}
    assert re.search(r"/branding/logo/.+\.png$", branding.get("logo_url", ""))
    assert isinstance(branding.get("created_at"), str)


def test_create_branding_rejects_a_colour_too_light_for_white_text(
    client: PDFGate,
) -> None:
    with pytest.raises(PDFGateError, match="status 400"):
        client.create_branding(
            CreateBrandingParams(
                name="Python SDK Acceptance Light",
                logo=FileParam(name="logo.png", data=LOGO_PNG),
                primary_color="#ffffff",
            )
        )


def test_get_branding_and_list_brandings_return_the_branding(
    client: PDFGate, state: dict[str, Any]
) -> None:
    branding = state["branding"]

    fetched = client.get_branding(GetBrandingParams(branding_id=branding["id"]))
    assert fetched.get("id") == branding["id"]
    assert fetched.get("logo_url") == branding["logo_url"]

    listed = client.list_brandings()
    brandings = listed.get("brandings", [])
    assert isinstance(brandings, list)
    assert any(item.get("id") == branding["id"] for item in brandings)


def test_update_branding_changes_the_name_and_removes_the_colour(
    client: PDFGate, state: dict[str, Any]
) -> None:
    updated = client.update_branding(
        UpdateBrandingParams(
            branding_id=state["branding"]["id"],
            name="Python SDK Acceptance Renamed",
            primary_color="",
        )
    )

    assert updated.get("name") == "Python SDK Acceptance Renamed"
    assert "primary_color" not in updated
    assert updated.get("metadata") == {"source": "python-sdk-acceptance"}
    assert updated.get("logo_width") == 240


def test_update_branding_replaces_the_logo_and_keeps_its_address(
    client: PDFGate, state: dict[str, Any]
) -> None:
    branding = state["branding"]

    updated = client.update_branding(
        UpdateBrandingParams(
            branding_id=branding["id"],
            logo=FileParam(name="new-logo.png", data=NEW_LOGO_PNG),
            primary_color="#1a1a1a",
        )
    )

    assert updated.get("logo_width") == 120
    assert updated.get("logo_height") == 120
    assert updated.get("logo_url") == branding["logo_url"]
    assert updated.get("primary_color") == "#1a1a1a"
    assert updated.get("name") == "Python SDK Acceptance Renamed"


def test_create_envelope_takes_branding_request_text_and_viewers(
    client: PDFGate, envelope_document_id: str, state: dict[str, Any]
) -> None:
    branding_id = state["branding"]["id"]
    stamp = uuid.uuid4().hex
    viewer_email = f"python-sdk-viewer-{stamp}@example.com"
    envelope = client.create_envelope(
        CreateEnvelopeParams(
            requester_name=REQUESTER_NAME,
            branding_id=branding_id,
            request_subject="Please sign {{documentName}}",
            request_note="Hi {{recipientName}},\n{{requesterName}} asks you to sign.",
            viewers=[EnvelopeViewer(email=viewer_email, name="Python SDK Viewer")],
            documents=[
                EnvelopeDocument(
                    source_document_id=envelope_document_id,
                    name="Branding Agreement",
                    recipients=[
                        EnvelopeRecipient(
                            email=f"python-sdk-branding-{stamp}@example.com",
                            name="Python SDK Branding Acceptance",
                            request_subject="For you only",
                            request_note="This message is for one recipient.",
                        )
                    ],
                )
            ],
        )
    )
    envelope_id = cast(str, envelope.get("id"))
    state["envelope_ids"].append(envelope_id)

    assert envelope.get("branding_id") == branding_id
    assert envelope.get("request_subject") == "Please sign {{documentName}}"
    assert (
        envelope.get("request_note")
        == "Hi {{recipientName}},\n{{requesterName}} asks you to sign."
    )
    viewers = envelope.get("viewers", [])
    assert len(viewers) == 1
    assert viewers[0].get("email") == viewer_email
    assert viewers[0].get("name") == "Python SDK Viewer"
    assert "preview_link" not in viewers[0]

    recipient = envelope.get("documents", [])[0].get("recipients", [])[0]
    assert recipient.get("request_subject") == "For you only"
    assert recipient.get("request_note") == "This message is for one recipient."

    fetched = client.get_envelope(GetEnvelopeParams(envelope_id=envelope_id))
    assert fetched.get("branding_id") == branding_id
    assert len(fetched.get("viewers", [])) == 1


def test_create_envelope_with_no_branding_has_no_branding(
    client: PDFGate, envelope_document_id: str, state: dict[str, Any]
) -> None:
    envelope = client.create_envelope(
        CreateEnvelopeParams(
            requester_name=REQUESTER_NAME,
            no_branding=True,
            documents=[
                EnvelopeDocument(
                    source_document_id=envelope_document_id,
                    name="No Branding Agreement",
                    recipients=[
                        EnvelopeRecipient(
                            email=f"python-sdk-nobrand-{uuid.uuid4().hex}@example.com",
                            name="Python SDK No Branding",
                        )
                    ],
                )
            ],
        )
    )
    state["envelope_ids"].append(cast(str, envelope.get("id")))

    assert "branding_id" not in envelope
    assert "viewers" not in envelope
    assert "request_subject" not in envelope


def test_create_envelope_rejects_unknown_placeholder_and_viewer_who_is_recipient(
    client: PDFGate, envelope_document_id: str
) -> None:
    email = f"python-sdk-refused-{uuid.uuid4().hex}@example.com"
    documents = [
        EnvelopeDocument(
            source_document_id=envelope_document_id,
            name="Refused Agreement",
            recipients=[EnvelopeRecipient(email=email, name="Python SDK Refused")],
        )
    ]

    with pytest.raises(PDFGateError, match="status 400.*unknownPlaceholder"):
        client.create_envelope(
            CreateEnvelopeParams(
                requester_name=REQUESTER_NAME,
                request_subject="Hello {{unknownPlaceholder}}",
                documents=documents,
            )
        )

    with pytest.raises(PDFGateError, match="status 400"):
        client.create_envelope(
            CreateEnvelopeParams(
                requester_name=REQUESTER_NAME,
                viewers=[EnvelopeViewer(email=email, name="Also A Recipient")],
                documents=documents,
            )
        )


def test_delete_branding_removes_the_branding(
    client: PDFGate, state: dict[str, Any]
) -> None:
    branding_id = state["branding"]["id"]

    client.delete_branding(DeleteBrandingParams(branding_id=branding_id))

    with pytest.raises(PDFGateError, match="status 404"):
        client.get_branding(GetBrandingParams(branding_id=branding_id))
