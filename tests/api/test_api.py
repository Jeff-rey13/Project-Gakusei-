import json

from fastapi.testclient import TestClient

from api.sessions import MAX_FILES
from engine.answer import NOT_FOUND
from tests.api.conftest import ScriptedLLM, upload
from tests.factories import make_pdf

OWL_PAGE = "The owl hunts at night. Owls can turn their heads 270 degrees."
TEA_PAGE = "Green tea is brewed at 80 degrees. Black tea needs boiling water."


def quoting(answer: str, quote: str) -> ScriptedLLM:
    return ScriptedLLM(
        lambda user: json.dumps(
            {"answer": answer, "short_answer": "x", "citations": [{"passage": 1, "quote": quote}]}
        )
    )


def test_session_cookie_is_locked_down(client: TestClient) -> None:
    cookie = client.get("/api/files").headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie


def test_upload_returns_pages_and_warnings(client: TestClient) -> None:
    body = upload(client, "../../etc/notes.pdf", make_pdf([OWL_PAGE, None])).json()
    assert body["name"] == "notes.pdf"  # path stripped, display text only
    assert body["pages"] == 2
    assert body["warnings"] == [
        "Page 2 has no text layer (looks like a scan), so it can't be searched."
    ]
    assert client.get("/api/files").json()[0]["id"] == body["id"]


def test_answer_cites_file_and_page_with_a_checked_quote(
    client: TestClient, model: ScriptedLLM
) -> None:
    model.reply = quoting("Owls hunt at night [1].", "The owl hunts at night.").reply
    upload(client, "owls.txt", f"Intro page.\f{OWL_PAGE}".encode())
    body = client.post("/api/ask", json={"question": "when does the owl hunt"}).json()
    assert body["status"] == "answered"
    assert body["text"] == "Owls hunt at night [1]."
    (citation,) = body["citations"]
    assert (citation["file_name"], citation["page"], citation["number"]) == ("owls.txt", 2, 1)
    assert set(body["working"]) == {"bm25", "embeddings", "hybrid", "rerank"}
    assert body["used_method"] == "rerank"


def test_citation_numbers_stay_fixed_for_the_session(
    client: TestClient, model: ScriptedLLM
) -> None:
    upload(client, "owls.txt", OWL_PAGE.encode())
    upload(client, "tea.txt", TEA_PAGE.encode())
    model.reply = quoting("Boiling [1].", "Black tea needs boiling water.").reply
    assert (
        client.post("/api/ask", json={"question": "black tea water"}).json()["citations"][0][
            "number"
        ]
        == 1
    )
    model.reply = quoting("Night [1].", "The owl hunts at night.").reply
    assert (
        client.post("/api/ask", json={"question": "owl hunts night"}).json()["text"] == "Night [2]."
    )
    model.reply = quoting("Boiling [1].", "Black tea needs boiling water.").reply
    assert (
        client.post("/api/ask", json={"question": "black tea boiling"}).json()["text"]
        == "Boiling [1]."
    )


def test_weak_evidence_skips_the_model(client: TestClient, model: ScriptedLLM) -> None:
    upload(client, "owls.txt", OWL_PAGE.encode())
    body = client.post("/api/ask", json={"question": "capital city of peru"}).json()
    assert body["status"] == "not_found"
    assert body["text"] == NOT_FOUND
    assert model.calls == []


def test_answers_are_cached(client: TestClient, model: ScriptedLLM) -> None:
    model.reply = quoting("Night [1].", "The owl hunts at night.").reply
    upload(client, "owls.txt", OWL_PAGE.encode())
    first = client.post("/api/ask", json={"question": "when does the owl hunt"}).json()
    second = client.post("/api/ask", json={"question": "When does the owl hunt "}).json()
    assert (first["cached"], second["cached"]) == (False, True)
    assert len(model.calls) == 1


def test_counting_questions_are_answered_in_code(client: TestClient, model: ScriptedLLM) -> None:
    upload(client, "owls.txt", f"{OWL_PAGE}\fAnother owl.".encode())
    body = client.post("/api/ask", json={"question": 'How many times does "owl" appear?'}).json()
    assert body == {
        **body,
        "status": "counted",
        "text": '"owl" appears 2 times: owls.txt p. 1 (1), owls.txt p. 2 (1).',
    }
    assert model.calls == []


def test_only_selected_files_are_searched(client: TestClient, model: ScriptedLLM) -> None:
    owl = upload(client, "owls.txt", OWL_PAGE.encode()).json()["id"]
    upload(client, "tea.txt", TEA_PAGE.encode())
    body = client.post(
        "/api/ask", json={"question": "black tea boiling water", "file_ids": [owl]}
    ).json()
    assert all(p["file_name"] == "owls.txt" for hits in body["working"].values() for p in hits)


def test_compare_runs_a_real_diff(client: TestClient, model: ScriptedLLM) -> None:
    model.reply = lambda user: json.dumps({"explanation": "The fee went up."})
    a = upload(client, "a.txt", b"Fee: 10 dollars.\nTerm: one year.").json()["id"]
    b = upload(client, "b.txt", b"Fee: 12 dollars.\nTerm: one year.").json()["id"]
    same = upload(client, "c.txt", b"Fee: 10 dollars.\nTerm: one year.").json()["id"]

    changed = client.post("/api/compare", json={"file_a": a, "file_b": b}).json()
    assert changed["changes"] == [
        {"kind": "changed", "before": "Fee: 10 dollars.", "after": "Fee: 12 dollars."}
    ]
    assert changed["explanation"] == "The fee went up."

    identical = client.post("/api/compare", json={"file_a": a, "file_b": same}).json()
    assert identical == {"identical": True, "changes": [], "explanation": "No differences found."}
    assert len(model.calls) == 1  # identical files never reach the model


def test_delete_my_files(client: TestClient) -> None:
    upload(client, "owls.txt", OWL_PAGE.encode())
    assert client.delete("/api/files").status_code == 204
    assert client.get("/api/files").json() == []


def test_file_limit(client: TestClient) -> None:
    for i in range(MAX_FILES):
        upload(client, f"{i}.txt", b"some text here")
    assert upload(client, "extra.txt", b"one too many").status_code == 400


def test_only_pdfs_are_served_back_and_never_as_html(client: TestClient) -> None:
    pdf = upload(client, "a.pdf", make_pdf([OWL_PAGE])).json()["id"]
    txt = upload(client, "a.txt", b"<html>hi</html>").json()["id"]
    served = client.get(f"/api/files/{pdf}/content")
    assert served.headers["content-type"] == "application/pdf"
    assert served.headers["x-content-type-options"] == "nosniff"
    assert client.get(f"/api/files/{txt}/content").status_code == 404


def test_responses_carry_a_strict_csp(client: TestClient) -> None:
    assert "default-src 'none'" in client.get("/health").headers["content-security-policy"]


def test_summary_questions_read_the_opening_passages(
    client: TestClient, model: ScriptedLLM
) -> None:
    model.reply = quoting("It is about owls [1].", "The owl hunts at night.").reply
    upload(client, "owls.txt", OWL_PAGE.encode())
    body = client.post("/api/ask", json={"question": "what does my source say?"}).json()
    assert body["status"] == "answered"
    assert body["citations"][0]["file_name"] == "owls.txt"
    assert body["working"] == {} and body["used_method"] is None


def test_questions_about_the_files_are_answered_in_code(
    client: TestClient, model: ScriptedLLM
) -> None:
    upload(client, "owls.txt", OWL_PAGE.encode())
    upload(client, "tea.txt", TEA_PAGE.encode())
    body = client.post("/api/ask", json={"question": "2 source uploaded right?"}).json()
    assert body["status"] == "counted"
    assert body["text"] == "You have 2 sources selected: owls.txt (1 page) and tea.txt (1 page)."
    assert model.calls == []


def test_follow_ups_are_searched_as_rewritten(client: TestClient, model: ScriptedLLM) -> None:
    def reply(user: str) -> str:
        if "Latest question:" in user:
            return json.dumps({"question": "when does the owl hunt"})
        return json.dumps(
            {
                "answer": "At night [1].",
                "short_answer": "night",
                "citations": [{"passage": 1, "quote": "The owl hunts at night."}],
            }
        )

    model.reply = reply
    upload(client, "owls.txt", OWL_PAGE.encode())
    history = [{"question": "tell me about owls", "answer": "Owls hunt [1]."}]
    body = client.post("/api/ask", json={"question": "and when?", "history": history}).json()
    assert body["status"] == "answered"
    assert body["searched_for"] == "when does the owl hunt"
    assert "Question: when does the owl hunt" in model.calls[-1]
