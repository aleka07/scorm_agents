from pathlib import Path

from scorm_agents.ingestion.converter import build_doc_id


def test_build_doc_id_path_hash_isolates_same_filename_across_jobs(tmp_path):
    """Bot doc_ids must differ even when users upload the same filename."""
    job_a = tmp_path / "uploads" / "100" / "jobs" / "job-a"
    job_b = tmp_path / "uploads" / "200" / "jobs" / "job-b"
    job_a.mkdir(parents=True)
    job_b.mkdir(parents=True)

    file_a = job_a / "unity.pdf"
    file_b = job_b / "unity.pdf"
    file_a.write_bytes(b"a")
    file_b.write_bytes(b"b")

    doc_id_a = build_doc_id(file_a, strategy="path_hash")
    doc_id_b = build_doc_id(file_b, strategy="path_hash")

    assert doc_id_a != doc_id_b
    assert doc_id_a.startswith("unity__")
    assert doc_id_b.startswith("unity__")
