"""Civic desk: eligibility rules and grievance completeness (no network, no keys)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def eligibility(client: TestClient, **answers: object) -> dict:
    response = client.post("/api/civic/eligibility", json={"answers": answers})
    assert response.status_code == 200, response.text
    return response.json()


def test_eligibility_vay_vandana_for_70_plus(bare_client: TestClient) -> None:
    sid = bare_client.post("/api/sessions", json={"demo": True, "language": "ta"}).json()["id"]
    body = bare_client.post("/api/civic/eligibility", json={"session_id": sid, "answers": {
        "age": 72, "lives_in_tamil_nadu": True, "has_ration_card": True,
        "income_below_1_2_lakh": True}}).json()
    assert body["scheme"] == "PM-JAY" and body["likely_eligible"] is True
    assert "Vay Vandana" in body["next_steps_en"] and "14555" in body["next_steps_en"]
    assert "1800 425 3993" in body["next_steps_en"]  # CMCHIS also likely, so it is added
    assert "not OPD visits" in body["next_steps_en"]
    assert "Aadhaar number or OTP" in body["next_steps_en"]
    assert "வய வந்தனா" in body["next_steps_native"]  # session language is Tamil
    assert any("hospital admission, not OPD" in r for r in body["reasons"])


def test_eligibility_cmchis_and_honest_unknowns(bare_client: TestClient) -> None:
    body = eligibility(bare_client, age=40, lives_in_tamil_nadu=True, has_ration_card=True,
                       income_below_1_2_lakh=True)
    assert body["scheme"] == "CMCHIS" and body["likely_eligible"] is True
    assert "announced in Aug 2026" in body["next_steps_en"] and "104" in body["next_steps_en"]

    body = eligibility(bare_client, age=40, lives_in_tamil_nadu=False, has_ration_card=True,
                       income_below_1_2_lakh=True)
    assert body["scheme"] == "PM-JAY" and body["likely_eligible"] is None
    assert any("not a Tamil Nadu resident" in r for r in body["reasons"])

    body = eligibility(bare_client, age=40, lives_in_tamil_nadu=True, has_ration_card=True,
                       income_below_1_2_lakh=False)
    assert body["likely_eligible"] is None  # PM-JAY unknown under 70: "check at 14555"
    assert any("above ₹1.2 lakh" in r for r in body["reasons"])

    body = eligibility(bare_client, age="35", lives_in_tamil_nadu="ஆமா", has_ration_card="இல்லை")
    assert any("family (ration) card" in r for r in body["reasons"])


def test_grievance_completeness_and_update(bare_client: TestClient) -> None:
    sid = bare_client.post("/api/sessions", json={"demo": True, "language": "en"}).json()["id"]
    first_text = "I waited four hours at the pharmacy and nobody came."
    with bare_client.websocket_connect("/ws/hospital") as ws:
        first = bare_client.post("/api/civic/grievance",
                                 json={"session_id": sid, "text": first_text, "language": "en"})
        msg = next(m for m in (ws.receive_json() for _ in range(10)) if m["type"] == "grievance.created")
    g = first.json()
    assert first.status_code == 200 and msg["data"]["id"] == g["id"]
    assert g["id"].startswith("OPD-GRV-") and len(g["id"].rsplit("-", 1)[1]) == 6
    assert g["category"] == "waiting_time"
    assert g["fields"]["department"] == "Pharmacy" and "today" in g["fields"]["when"]
    assert g["missing_fields"] == ["what_you_want"]
    assert g["completeness"] == 0.8 and g["status"] == "draft"
    assert "(still needed)" in g["draft_en"]

    combined = first_text + "\nwhat you want: action against the staff and a reply"
    second = bare_client.post("/api/civic/grievance",
                              json={"session_id": sid, "text": combined, "language": "en"}).json()
    assert second["id"] == g["id"]  # same reference, no duplicate
    assert second["missing_fields"] == [] and second["completeness"] == 1.0
    assert second["status"] == "filed"
    assert "action against the staff" in second["fields"]["what_you_want"]
    assert [x["id"] for x in bare_client.get("/api/civic/grievances").json()] == [g["id"]]


def test_grievance_without_session_scrubs_ids(bare_client: TestClient) -> None:
    text = "The toilet was very dirty. My aadhaar is 1234 5678 9012 and OTP 482913."
    g = bare_client.post("/api/civic/grievance", json={"text": text, "language": "en"}).json()
    assert g["category"] == "cleanliness" and g["fields"]["department"] == "Toilets"
    assert set(g["missing_fields"]) == {"when", "what_you_want"}
    assert g["completeness"] == 0.6
    blob = str(g)
    assert "1234 5678 9012" not in blob and "482913" not in blob


def test_grievance_tamil_draft(bare_client: TestClient) -> None:
    sid = bare_client.post("/api/sessions", json={"demo": True, "language": "ta"}).json()["id"]
    text = "மருந்தகத்தில் மருந்து இல்லை என்று வெளியே வாங்கச் சொன்னார்கள். பணம் திருப்பித் தர வேண்டும்."
    g = bare_client.post("/api/civic/grievance",
                         json={"session_id": sid, "text": text, "language": "ta"}).json()
    assert g["category"] in ("medicine_unavailable", "fees_asked")
    assert "what_you_want" in g["fields"]
    assert "குறிப்பு எண்" in g["draft_native"] and "patient's words, Tamil" in g["draft_en"]
