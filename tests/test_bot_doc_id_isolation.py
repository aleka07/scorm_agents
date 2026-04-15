from pathlib import Path

from scorm_agents.ingestion.converter import build_doc_id


def test_build_doc_id_content_hash_isolates_different_content(tmp_path):
    """Same filename but different content → different doc_ids (user isolation)."""
    job_a = tmp_path / "uploads" / "100" / "jobs" / "job-a"
    job_b = tmp_path / "uploads" / "200" / "jobs" / "job-b"
    job_a.mkdir(parents=True)
    job_b.mkdir(parents=True)

    file_a = job_a / "unity.pdf"
    file_b = job_b / "unity.pdf"
    file_a.write_bytes(b"content for user A")
    file_b.write_bytes(b"content for user B")

    doc_id_a = build_doc_id(file_a, strategy="content_hash")
    doc_id_b = build_doc_id(file_b, strategy="content_hash")

    assert doc_id_a != doc_id_b
    assert doc_id_a.startswith("unity__")
    assert doc_id_b.startswith("unity__")


def test_build_doc_id_content_hash_deduplicates_same_content(tmp_path):
    """Same file content uploaded to different paths → same doc_id (no re-ingestion)."""
    job_a = tmp_path / "uploads" / "100" / "jobs" / "job-a"
    job_b = tmp_path / "uploads" / "200" / "jobs" / "job-b"
    job_a.mkdir(parents=True)
    job_b.mkdir(parents=True)

    same_bytes = b"identical course material"
    file_a = job_a / "unity.pdf"
    file_b = job_b / "unity.pdf"
    file_a.write_bytes(same_bytes)
    file_b.write_bytes(same_bytes)

    doc_id_a = build_doc_id(file_a, strategy="content_hash")
    doc_id_b = build_doc_id(file_b, strategy="content_hash")

    assert doc_id_a == doc_id_b
