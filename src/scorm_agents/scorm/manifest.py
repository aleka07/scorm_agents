"""SCORM 1.2 imsmanifest.xml generator."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from xml.dom import minidom

from scorm_agents.architect.schema import CourseStructure


def generate_manifest(course_structure: CourseStructure, mastery_score: int = 70) -> str:
    """Generate a valid SCORM 1.2 imsmanifest.xml.

    Produces one SCO per lesson, with proper SCORM 1.2 namespaces,
    metadata, organizations, and resources sections.

    Args:
        course_structure: The course modules → lessons structure.
        mastery_score: Passing score (0-100) set as adlcp:masteryscore.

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
        f"{ns_manifest} imscp_rootv1p1p2.xsd "
        f"{ns_adlcp} adlcp_rootv1p2.xsd",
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

    # Track all resource identifiers
    lesson_index = 0

    for mi, module in enumerate(course_structure.modules):
        # Module-level item (grouping only, not a SCO)
        module_item = ET.SubElement(organization, f"{{{ns_manifest}}}item")
        module_item.set("identifier", f"module_{mi}")
        module_item.set("isvisible", "true")

        module_title_el = ET.SubElement(module_item, f"{{{ns_manifest}}}title")
        module_title_el.text = module.title

        for li, lesson in enumerate(module.lessons):
            filename = f"m{mi}_l{li}.html"
            resource_id = f"res_m{mi}_l{li}"

            # Lesson item (SCO)
            lesson_item = ET.SubElement(module_item, f"{{{ns_manifest}}}item")
            lesson_item.set("identifier", f"item_m{mi}_l{li}")
            lesson_item.set("identifierref", resource_id)
            lesson_item.set("isvisible", "true")

            lesson_title_el = ET.SubElement(lesson_item, f"{{{ns_manifest}}}title")
            lesson_title_el.text = lesson.title

            # Mastery score on each SCO item
            mastery_el = ET.SubElement(lesson_item, f"{{{ns_adlcp}}}masteryscore")
            mastery_el.text = str(mastery_score)

            # Resource entry
            resource = ET.SubElement(resources, f"{{{ns_manifest}}}resource")
            resource.set("identifier", resource_id)
            resource.set("type", "webcontent")
            resource.set(f"{{{ns_adlcp}}}scormtype", "sco")
            resource.set("href", filename)

            # Files within the resource
            file_el = ET.SubElement(resource, f"{{{ns_manifest}}}file")
            file_el.set("href", filename)

            lesson_index += 1

    # Shared resources: scorm_api.js and style.css (referenced by all SCOs)
    # Add as a separate asset resource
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
