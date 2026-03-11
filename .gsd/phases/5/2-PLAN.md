---
phase: 5
plan: 2
wave: 2
---

# Plan 5.2: Live E2E Pipeline Validation with V1.1 Features

## Objective
Run the full pipeline with live vLLM infrastructure and a real PDF document, with all v1.1 features enabled (`--langfuse`, `--goal`), then validate: (1) SCORM ZIP produced with light-theme CSS, (2) Langfuse traces visible in dashboard, (3) progress output printed for all stages, (4) architect respected user goals. This is the final acceptance gate for milestone v1.1.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md
- tests/test_e2e_pipeline.py
- src/scorm_agents/cli.py

## Tasks

<task type="auto">
  <name>Run live pipeline with all v1.1 flags</name>
  <files>tests/test_e2e_pipeline.py</files>
  <action>
    Run the E2E pipeline test with `--langfuse` and `--goal` flags enabled:

    ```bash
    uv run scorm-agents create \
      --docs docs/ \
      --output /tmp/scorm_v11_verify \
      --langfuse \
      --goal "Focus on safety procedures and compliance" \
      --mastery-score 70
    ```

    If the test requires interactive approval, use `--config` with a minimal YAML to skip interactive mode.

    After the pipeline completes, validate:
    1. SCORM ZIP exists in `/tmp/scorm_v11_verify/`
    2. The ZIP contains `imsmanifest.xml`, `scorm_api.js`, `style.css`, and at least one `.html` file
    3. `style.css` inside the ZIP contains light-theme tokens (warm off-white background, not dark)
    4. HTML files contain SCORM API references
    5. Console output contains progress stage headers (`═══ Stage`)
    6. Console output shows Langfuse trace URL
  </action>
  <verify>
    # Verify ZIP structure
    python -c "
    import zipfile
    z = zipfile.ZipFile(list(__import__('pathlib').Path('/tmp/scorm_v11_verify').glob('*.zip'))[0])
    names = z.namelist()
    assert 'imsmanifest.xml' in names
    assert 'style.css' in names
    css = z.read('style.css').decode()
    assert '#f8f6f3' in css or 'f8f6f3' in css, 'Light theme background token missing'
    print('✅ ZIP structure valid, light theme confirmed')
    "
  </verify>
  <done>Pipeline completes, ZIP passes all structural checks, Langfuse trace URL printed, progress output visible.</done>
</task>

<task type="checkpoint:human-verify">
  <name>Verify Langfuse dashboard shows traces</name>
  <files></files>
  <action>
    Open Langfuse dashboard at http://192.168.8.10:3000 and verify:
    1. A new trace appears from the pipeline run
    2. The trace contains spans for: ingestion, architect, writer, assessment
    3. Each LLM call shows model name, token counts, and latency

    Then open the generated HTML files from the ZIP in a browser and verify:
    1. Light theme renders correctly (warm off-white background, dark text)
    2. Assessment questions display properly
    3. SCORM navigation works
  </action>
  <verify>User confirms visual inspection passes</verify>
  <done>User confirms Langfuse traces present + light theme renders correctly in browser.</done>
</task>

## Success Criteria
- [ ] Full pipeline run completes with `--langfuse` and `--goal` flags
- [ ] SCORM ZIP passes structural validation
- [ ] Light theme CSS confirmed in output package
- [ ] Langfuse dashboard shows traces with LLM spans
- [ ] Progress output covers all pipeline stages
- [ ] User confirms visual quality of light theme in browser
