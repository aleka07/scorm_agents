"""SCORM 1.2 imsmanifest.xml generator."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from xml.dom import minidom

from scorm_agents.architect.schema import CourseStructure


def generate_manifest(
    course_structure: CourseStructure,
    mastery_score: int = 80,  # Changed from 70 to 80 per SCO-06
    has_module_tests: bool = True,
    has_final_test: bool = True,
) -> str:
    """Generate a valid SCORM 1.2 imsmanifest.xml with separate SCO items.

    Produces separate SCOs for lessons, module tests, and final test with
    proper hierarchical organization. Supports free navigation (no prerequisites).

    Args:
        course_structure: The course modules → lessons structure.
        mastery_score: Passing score (0-100) for assessments. Default 80.
        has_module_tests: If True, include module test SCOs per module.
        has_final_test: If True, include final test SCO at organization level.

    Returns:
        Pretty-printed XML string.
    """
    # ── Namespaces ────────────────────────────────────────────────────────
    ns_manifest = "http://www.imsproject.org/xsd/imscp_rootv1p1p2"
    ns_adlcp = "http://www.adlnet.org/xsd/adlcp_rootv1p2"
    ns_xsi = "http://www.w3.org/2001/XMLSchema-instance"

    # Register namespaces so ElementTree uses prefixes instead of ns0/ns1
    ET.register_namespace("", ns_manifest)
    ET.register_namespace("adlcp", ns_adlcp)
    ET.register_namespace("xsi", ns_xsi)

    # ── Root <manifest> ───────────────────────────────────────────────────
    manifest = ET.Element(f"{{{ns_manifest}}}manifest")
    manifest.set("identifier", "scorm_agents_course")
    manifest.set("version", "1.0")
    manifest.set(
        f"{{{ns_xsi}}}schemaLocation",
        f"{ns_manifest} imscp_rootv1p1p2.xsd {ns_adlcp} adlcp_rootv1p2.xsd",
    )

    # ── <metadata> ────────────────────────────────────────────────────────
    metadata = ET.SubElement(manifest, f"{{{ns_manifest}}}metadata")
    schema = ET.SubElement(metadata, f"{{{ns_manifest}}}schema")
    schema.text = "ADL SCORM"
    schema_ver = ET.SubElement(metadata, f"{{{ns_manifest}}}schemaversion")
    schema_ver.text = "1.2"

    # ── <organizations> ───────────────────────────────────────────────────
    organizations = ET.SubElement(manifest, f"{{{ns_manifest}}}organizations")
    organizations.set("default", "org_default")

    organization = ET.SubElement(organizations, f"{{{ns_manifest}}}organization")
    organization.set("identifier", "org_default")

    org_title = ET.SubElement(organization, f"{{{ns_manifest}}}title")
    org_title.text = course_structure.title

    # ── <resources> ───────────────────────────────────────────────────────
    resources = ET.SubElement(manifest, f"{{{ns_manifest}}}resources")

    # Build organization structure with separate SCO items
    for mi, module in enumerate(course_structure.modules):
        # Module-level item (grouping container, NOT a SCO - no identifierref)
        module_item = ET.SubElement(organization, f"{{{ns_manifest}}}item")
        module_item.set("identifier", f"module_{mi}")
        module_item.set("isvisible", "true")

        module_title_el = ET.SubElement(module_item, f"{{{ns_manifest}}}title")
        module_title_el.text = module.title

        # Lesson SCO items under module
        for li, lesson in enumerate(module.lessons):
            lesson_filename = f"m{mi}_l{li}.html"
            lesson_resource_id = f"res_m{mi}_l{li}"

            # Lesson item (SCO) - NO prerequisites (free navigation per D-01)
            lesson_item = ET.SubElement(module_item, f"{{{ns_manifest}}}item")
            lesson_item.set("identifier", f"item_m{mi}_l{li}")
            lesson_item.set("identifierref", lesson_resource_id)
            lesson_item.set("isvisible", "true")

            lesson_title_el = ET.SubElement(lesson_item, f"{{{ns_manifest}}}title")
            lesson_title_el.text = lesson.title
            # NO adlcp:masteryscore on lessons - completion-based only per SCO-01

            # Lesson resource entry
            lesson_resource = ET.SubElement(resources, f"{{{ns_manifest}}}resource")
            lesson_resource.set("identifier", lesson_resource_id)
            lesson_resource.set("type", "webcontent")
            lesson_resource.set(f"{{{ns_adlcp}}}scormtype", "sco")
            lesson_resource.set("href", lesson_filename)

            lesson_file_el = ET.SubElement(lesson_resource, f"{{{ns_manifest}}}file")
            lesson_file_el.set("href", lesson_filename)

        # Module test SCO item (if enabled)
        if has_module_tests:
            test_filename = f"m{mi}_test.html"
            test_resource_id = f"res_m{mi}_test"

            test_item = ET.SubElement(module_item, f"{{{ns_manifest}}}item")
            test_item.set("identifier", f"item_m{mi}_test")
            test_item.set("identifierref", test_resource_id)
            test_item.set("isvisible", "true")

            test_title_el = ET.SubElement(test_item, f"{{{ns_manifest}}}title")
            test_title_el.text = f"{module.title} Test"

            # Mastery score for module test (assessment-based)
            test_mastery_el = ET.SubElement(test_item, f"{{{ns_adlcp}}}masteryscore")
            test_mastery_el.text = str(mastery_score)

            # Module test resource entry
            test_resource = ET.SubElement(resources, f"{{{ns_manifest}}}resource")
            test_resource.set("identifier", test_resource_id)
            test_resource.set("type", "webcontent")
            test_resource.set(f"{{{ns_adlcp}}}scormtype", "sco")
            test_resource.set("href", test_filename)

            test_file_el = ET.SubElement(test_resource, f"{{{ns_manifest}}}file")
            test_file_el.set("href", test_filename)

    # Final test SCO item at organization root level (if enabled)
    if has_final_test:
        final_test_filename = "final_test.html"
        final_test_resource_id = "res_final_test"

        final_test_item = ET.SubElement(organization, f"{{{ns_manifest}}}item")
        final_test_item.set("identifier", "item_final_test")
        final_test_item.set("identifierref", final_test_resource_id)
        final_test_item.set("isvisible", "true")

        final_test_title_el = ET.SubElement(final_test_item, f"{{{ns_manifest}}}title")
        final_test_title_el.text = "Final Test"

        # Mastery score for final test
        final_test_mastery_el = ET.SubElement(
            final_test_item, f"{{{ns_adlcp}}}masteryscore"
        )
        final_test_mastery_el.text = str(mastery_score)

        # Final test resource entry
        final_test_resource = ET.SubElement(resources, f"{{{ns_manifest}}}resource")
        final_test_resource.set("identifier", final_test_resource_id)
        final_test_resource.set("type", "webcontent")
        final_test_resource.set(f"{{{ns_adlcp}}}scormtype", "sco")
        final_test_resource.set("href", final_test_filename)

        final_test_file_el = ET.SubElement(
            final_test_resource, f"{{{ns_manifest}}}file"
        )
        final_test_file_el.set("href", final_test_filename)

    # Shared resources: scorm_api.js and style.css (referenced by all SCOs)
    shared_resource = ET.SubElement(resources, f"{{{ns_manifest}}}resource")
    shared_resource.set("identifier", "res_shared")
    shared_resource.set("type", "webcontent")
    shared_resource.set(f"{{{ns_adlcp}}}scormtype", "asset")

    for shared_file in ["scorm_api.js", "style.css"]:
        sf = ET.SubElement(shared_resource, f"{{{ns_manifest}}}file")
        sf.set("href", shared_file)

    # ── Pretty-print ──────────────────────────────────────────────────────
    rough = ET.tostring(manifest, encoding="unicode", xml_declaration=False)
    dom = minidom.parseString(rough)

    # Add XML declaration and return pretty-printed
    return dom.toprettyxml(indent="  ", encoding=None)
