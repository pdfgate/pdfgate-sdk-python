import os
import time
from typing import Any, Iterator, cast

import pytest
from pdfgate.errors import PDFGateError
from pdfgate.params import (
    CreateSigningTemplateEnvelopeParams,
    CreateSigningTemplateParams,
    DeleteDocumentParams,
    DeleteEnvelopeParams,
    DeleteRecipientParams,
    DeleteSigningTemplateParams,
    GeneratePDFParams,
    GetEnvelopeParams,
    GetSigningTemplateParams,
    ListSigningTemplatesParams,
    SigningTemplateDocument,
    SigningTemplateEnvelopeDocument,
    SigningTemplateEnvelopeRecipient,
    UpdateSigningTemplateParams,
    VoidEnvelopeParams,
)
from pdfgate.pdfgate import PDFGate

_SOURCE_HTML = """
<html><body style="font-family:Arial;padding:40px">
  <h2>{title}</h2>
  <div>
    <input type="text" name="employee_name" pdfgate-role="employee" style="width:300px;height:30px">
  </div>
  <div style="margin-top:30px">
    <pdfgate-signature-field name="employee_signature" pdfgate-role="employee" style="width:200px;height:60px"></pdfgate-signature-field>
  </div>
  <div style="margin-top:30px">
    <pdfgate-signature-field name="manager_signature" pdfgate-role="manager" style="width:200px;height:60px"></pdfgate-signature-field>
  </div>
</body></html>
"""

REQUESTER_NAME = "PDFGate Python SDK Acceptance Tests"


@pytest.fixture(scope="module")
def client() -> PDFGate:
    return PDFGate(api_key=os.getenv("PDFGATE_API_KEY", ""))


@pytest.fixture(scope="module")
def state(client: PDFGate) -> Iterator[dict[str, Any]]:
    # The tests run in the order they are written and share the signing
    # template. The envelope is never sent and its recipients are embedded, so
    # no emails are delivered.
    shared: dict[str, Any] = {
        "source_document_ids": [],
        "template": None,
        "envelope": None,
    }

    yield shared

    # Every step is tried, so one failed call leaves nothing else behind.
    envelope = shared["envelope"]
    if envelope is not None:
        try:
            client.void_envelope(
                VoidEnvelopeParams(
                    envelope_id=envelope["id"], reason="Acceptance test cleanup"
                )
            )
        except PDFGateError:
            pass
        try:
            client.delete_envelope(DeleteEnvelopeParams(envelope_id=envelope["id"]))
        except PDFGateError:
            pass
        for document in envelope.get("documents", []):
            for recipient in document.get("recipients", []):
                try:
                    client.delete_recipient(
                        DeleteRecipientParams(recipient_id=recipient["recipient_id"])
                    )
                except PDFGateError:
                    pass
    if shared["template"] is not None:
        try:
            client.delete_signing_template(
                DeleteSigningTemplateParams(
                    signing_template_id=shared["template"]["id"]
                )
            )
        except PDFGateError:
            pass
    for document_id in shared["source_document_ids"]:
        try:
            client.delete_document(DeleteDocumentParams(document_id=document_id))
        except PDFGateError:
            pass


def _generate_source_document(
    client: PDFGate, state: dict[str, Any], title: str
) -> str:
    document = client.generate_pdf(
        GeneratePDFParams(
            html=_SOURCE_HTML.format(title=title), enable_form_fields=True
        )
    )
    document_id = cast(str, document.get("id"))
    state["source_document_ids"].append(document_id)
    return document_id


def test_create_signing_template_copies_the_document_and_returns_roles_and_fields(
    client: PDFGate, state: dict[str, Any]
) -> None:
    source_document_id = _generate_source_document(client, state, "Employment contract")

    template = client.create_signing_template(
        CreateSigningTemplateParams(
            name="Python SDK Acceptance",
            documents=[
                SigningTemplateDocument(
                    source_document_id=source_document_id, name="Contract"
                )
            ],
            metadata={"source": "python-sdk-acceptance"},
        )
    )
    state["template"] = template

    assert isinstance(template.get("id"), str)
    assert template.get("name") == "Python SDK Acceptance"
    assert "version" not in template
    assert "updated_at" not in template
    assert template.get("metadata") == {"source": "python-sdk-acceptance"}
    assert isinstance(template.get("created_at"), str)
    documents = template.get("documents", [])
    assert len(documents) == 1
    assert documents[0].get("name") == "Contract"
    assert isinstance(documents[0].get("document_id"), str)
    assert documents[0].get("document_id") != source_document_id
    roles = documents[0].get("roles", [])
    assert [role.get("name") for role in roles] == ["employee", "manager"]
    employee_fields = roles[0].get("fields", [])
    assert [
        f"{field.get('name')}:{field.get('type')}" for field in employee_fields
    ] == [
        "employee_name:text",
        "employee_signature:signature",
    ]
    assert employee_fields[0].get("required") is True
    assert employee_fields[0].get("page") == 1


def test_create_signing_template_rejects_a_source_document_that_does_not_exist(
    client: PDFGate,
) -> None:
    with pytest.raises(PDFGateError, match="status 404"):
        client.create_signing_template(
            CreateSigningTemplateParams(
                name="Python SDK Acceptance Missing",
                documents=[
                    SigningTemplateDocument(
                        source_document_id="000000000000000000000000",
                        name="Contract",
                    )
                ],
            )
        )


def test_get_signing_template_and_list_signing_templates_return_the_template(
    client: PDFGate, state: dict[str, Any]
) -> None:
    template = state["template"]

    fetched = client.get_signing_template(
        GetSigningTemplateParams(signing_template_id=template["id"])
    )
    assert fetched.get("id") == template["id"]
    assert (
        fetched.get("documents", [])[0].get("document_id")
        == template["documents"][0]["document_id"]
    )

    listed = client.list_signing_templates()
    signing_templates = listed.get("signing_templates", [])
    assert any(item.get("id") == template["id"] for item in signing_templates)
    pagination = listed.get("pagination", {})
    assert pagination.get("page") == 1
    assert pagination.get("limit") == 20
    assert isinstance(pagination.get("total_records"), int)
    assert isinstance(pagination.get("total_pages"), int)

    first_only = client.list_signing_templates(
        ListSigningTemplatesParams(page=1, limit=1)
    )
    first_templates = first_only.get("signing_templates", [])
    assert len(first_templates) == 1
    assert first_templates[0].get("id") == template["id"]
    assert first_only.get("pagination", {}).get("limit") == 1


def test_update_signing_template_changes_name_and_metadata_and_keeps_the_documents(
    client: PDFGate, state: dict[str, Any]
) -> None:
    template = state["template"]

    updated = client.update_signing_template(
        UpdateSigningTemplateParams(
            signing_template_id=template["id"],
            name="Python SDK Acceptance Renamed",
            metadata={"source": "python-sdk-acceptance", "round": "2"},
        )
    )

    assert updated.get("name") == "Python SDK Acceptance Renamed"
    assert updated.get("metadata") == {
        "source": "python-sdk-acceptance",
        "round": "2",
    }
    assert (
        updated.get("documents", [])[0].get("document_id")
        == template["documents"][0]["document_id"]
    )
    assert isinstance(updated.get("updated_at"), str)


def test_update_signing_template_rejects_a_request_without_a_field_to_change(
    client: PDFGate, state: dict[str, Any]
) -> None:
    with pytest.raises(PDFGateError, match="status 400"):
        client.update_signing_template(
            UpdateSigningTemplateParams(signing_template_id=state["template"]["id"])
        )


def test_create_signing_template_envelope_creates_an_unsent_envelope_with_version_1(
    client: PDFGate, state: dict[str, Any]
) -> None:
    template = state["template"]
    template_document_id = template["documents"][0]["document_id"]
    stamp = int(time.time() * 1000)

    envelope = client.create_signing_template_envelope(
        CreateSigningTemplateEnvelopeParams(
            signing_template_id=template["id"],
            requester_name=REQUESTER_NAME,
            metadata={"source": "python-sdk-acceptance"},
            documents=[
                SigningTemplateEnvelopeDocument(
                    document_id=template_document_id,
                    recipients=[
                        SigningTemplateEnvelopeRecipient(
                            role="employee",
                            email=f"python-template-employee-{stamp}@example.com",
                            name="Anna Smith",
                            embedded=True,
                        ),
                        SigningTemplateEnvelopeRecipient(
                            role="manager",
                            email=f"python-template-manager-{stamp}@example.com",
                            name="John Doe",
                            embedded=True,
                        ),
                    ],
                )
            ],
        )
    )
    state["envelope"] = envelope
    envelope_id = cast(str, envelope.get("id"))

    assert envelope.get("status") == "created"
    assert envelope.get("template") == {"id": template["id"], "version": 1}
    documents = envelope.get("documents", [])
    assert len(documents) == 1
    assert isinstance(documents[0].get("source_document_id"), str)
    assert documents[0].get("source_document_id") != template_document_id
    assert len(documents[0].get("recipients", [])) == 2

    fetched_envelope = client.get_envelope(GetEnvelopeParams(envelope_id=envelope_id))
    assert fetched_envelope.get("template") == {"id": template["id"], "version": 1}

    fetched_template = client.get_signing_template(
        GetSigningTemplateParams(signing_template_id=template["id"])
    )
    assert fetched_template.get("version") == 1


def test_create_signing_template_envelope_rejects_a_role_that_has_no_recipient(
    client: PDFGate, state: dict[str, Any]
) -> None:
    template = state["template"]
    stamp = int(time.time() * 1000)

    with pytest.raises(PDFGateError, match="status 400"):
        client.create_signing_template_envelope(
            CreateSigningTemplateEnvelopeParams(
                signing_template_id=template["id"],
                requester_name=REQUESTER_NAME,
                documents=[
                    SigningTemplateEnvelopeDocument(
                        document_id=template["documents"][0]["document_id"],
                        recipients=[
                            SigningTemplateEnvelopeRecipient(
                                role="employee",
                                email=f"python-template-refused-{stamp}@example.com",
                                name="Anna Smith",
                                embedded=True,
                            )
                        ],
                    )
                ],
            )
        )


def test_update_signing_template_replaces_the_documents_with_new_copies(
    client: PDFGate, state: dict[str, Any]
) -> None:
    template = state["template"]
    second_source_document_id = _generate_source_document(
        client, state, "Employment contract, second edition"
    )

    updated = client.update_signing_template(
        UpdateSigningTemplateParams(
            signing_template_id=template["id"],
            documents=[
                SigningTemplateDocument(
                    source_document_id=second_source_document_id, name="Contract v2"
                )
            ],
        )
    )

    documents = updated.get("documents", [])
    assert len(documents) == 1
    assert documents[0].get("name") == "Contract v2"
    assert isinstance(documents[0].get("document_id"), str)
    assert documents[0].get("document_id") != template["documents"][0]["document_id"]
    # The version only moves when an envelope is created from the new state.
    assert updated.get("version") == 1

    unchanged_envelope = client.get_envelope(
        GetEnvelopeParams(envelope_id=state["envelope"]["id"])
    )
    assert unchanged_envelope.get("template") == {"id": template["id"], "version": 1}


def test_delete_signing_template_removes_the_template_and_keeps_the_envelope(
    client: PDFGate, state: dict[str, Any]
) -> None:
    template_id = state["template"]["id"]

    client.delete_signing_template(
        DeleteSigningTemplateParams(signing_template_id=template_id)
    )

    with pytest.raises(PDFGateError, match="status 404"):
        client.get_signing_template(
            GetSigningTemplateParams(signing_template_id=template_id)
        )

    kept_envelope = client.get_envelope(
        GetEnvelopeParams(envelope_id=state["envelope"]["id"])
    )
    assert kept_envelope.get("template") == {"id": template_id, "version": 1}
    state["template"] = None
