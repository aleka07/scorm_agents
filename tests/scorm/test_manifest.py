"""Tests for SCORM manifest structure per SCO-04 and SCO-05 requirements."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from scorm_agents.architect.schema import CourseStructure, Lesson, Module
from scorm_agents.scorm.manifest import generate_manifest


class TestSeparateScoItems:
    """Test SCO-04: Separate manifest items for lessons and tests."""

    def test_separate_sco_items(self) -> None:
        """Verify XML contains lesson and test item identifiers."""
        # Arrange: Create course with 1 module, 2 lessons
        course = CourseStructure(
            title="Test Course",
            modules=[
                Module(
                    title="Module 1",
                    lessons=[Lesson(title="Lesson 1.1"), Lesson(title="Lesson 1.2")],
                )
            ],
        )

        # Act: Generate manifest
        xml = generate_manifest(course)

        # Assert: All item identifiers present
        assert "item_m0_l0" in xml, "Lesson 1 item identifier missing"
        assert "item_m0_l1" in xml, "Lesson 2 item identifier missing"
        assert "item_m0_test" in xml, "Module test item identifier missing"
        assert "item_final_test" in xml, "Final test item identifier missing"

        # Assert: All identifierref attributes present
        assert 'identifierref="res_m0_l0"' in xml, "Lesson 1 resource reference missing"
        assert 'identifierref="res_m0_l1"' in xml, "Lesson 2 resource reference missing"
        assert 'identifierref="res_m0_test"' in xml, (
            "Module test resource reference missing"
        )
        assert 'identifierref="res_final_test"' in xml, (
            "Final test resource reference missing"
        )

    def test_multiple_modules_with_tests(self) -> None:
        """Verify separate items for multiple modules."""
        course = CourseStructure(
            title="Multi-Module Course",
            modules=[
                Module(title="Module 1", lessons=[Lesson(title="L1")]),
                Module(title="Module 2", lessons=[Lesson(title="L2")]),
            ],
        )

        xml = generate_manifest(course)

        # Both modules have test items
        assert "item_m0_test" in xml
        assert "item_m1_test" in xml
        # Both modules have lesson items
        assert "item_m0_l0" in xml
        assert "item_m1_l0" in xml
        # Only one final test
        assert xml.count("item_final_test") == 1


class TestManifestHierarchy:
    """Test SCO-05: Manifest structure hierarchy."""

    def test_manifest_hierarchy(self) -> None:
        """Verify module items contain nested lesson and test items."""
        course = CourseStructure(
            title="Hierarchical Course",
            modules=[
                Module(
                    title="Module 1",
                    lessons=[Lesson(title="Lesson 1"), Lesson(title="Lesson 2")],
                )
            ],
        )

        xml = generate_manifest(course)
        root = ET.fromstring(xml)

        # Define namespaces
        ns = {"manifest": "http://www.imsproject.org/xsd/imscp_rootv1p1p2"}

        # Find organization
        org = root.find(".//manifest:organization", ns)
        assert org is not None

        # Find module item
        module_item = org.find("./manifest:item[@identifier='module_0']", ns)
        assert module_item is not None, "Module 0 item not found"

        # Verify lessons are nested under module
        lesson1 = module_item.find("./manifest:item[@identifier='item_m0_l0']", ns)
        lesson2 = module_item.find("./manifest:item[@identifier='item_m0_l1']", ns)
        module_test = module_item.find(
            "./manifest:item[@identifier='item_m0_test']", ns
        )

        assert lesson1 is not None, "Lesson 1 not nested under module"
        assert lesson2 is not None, "Lesson 2 not nested under module"
        assert module_test is not None, "Module test not nested under module"

        # Verify final test is at organization level (not under module)
        final_test_in_module = module_item.find(
            "./manifest:item[@identifier='item_final_test']", ns
        )
        final_test_in_org = org.find(
            "./manifest:item[@identifier='item_final_test']", ns
        )

        assert final_test_in_module is None, "Final test should not be under module"
        assert final_test_in_org is not None, (
            "Final test should be at organization level"
        )

    def test_module_as_grouping_container(self) -> None:
        """Verify module items have no identifierref (not SCOs)."""
        course = CourseStructure(
            title="Test Course",
            modules=[Module(title="Module 1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course)
        root = ET.fromstring(xml)
        ns = {"manifest": "http://www.imsproject.org/xsd/imscp_rootv1p1p2"}

        # Module item should NOT have identifierref
        module_item = root.find(".//manifest:item[@identifier='module_0']", ns)
        assert module_item is not None
        assert module_item.get("identifierref") is None, (
            "Module should not have identifierref"
        )

        # Lesson item SHOULD have identifierref
        lesson_item = root.find(".//manifest:item[@identifier='item_m0_l0']", ns)
        assert lesson_item is not None
        assert lesson_item.get("identifierref") == "res_m0_l0"


class TestNoPrerequisites:
    """Test D-01: Free navigation with no prerequisites."""

    def test_no_prerequisites(self) -> None:
        """Verify XML does not contain adlcp:prerequisites elements."""
        course = CourseStructure(
            title="Free Navigation Course",
            modules=[Module(title="M1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course)

        # Case-insensitive check for prerequisites
        xml_lower = xml.lower()
        assert "prerequisites" not in xml_lower, (
            "Manifest should not have prerequisites elements"
        )


class TestMasteryScore:
    """Test SCO-06: Mastery score configuration."""

    def test_mastery_score_on_tests_only(self) -> None:
        """Verify masteryscore on tests but not lessons."""
        course = CourseStructure(
            title="Mastery Test Course",
            modules=[Module(title="Module 1", lessons=[Lesson(title="Lesson 1")])],
        )

        xml = generate_manifest(course)
        root = ET.fromstring(xml)

        ns = {
            "manifest": "http://www.imsproject.org/xsd/imscp_rootv1p1p2",
            "adlcp": "http://www.adlnet.org/xsd/adlcp_rootv1p2",
        }

        # Lesson should NOT have masteryscore
        lesson = root.find(".//manifest:item[@identifier='item_m0_l0']", ns)
        assert lesson is not None
        lesson_mastery = lesson.find("adlcp:masteryscore", ns)
        assert lesson_mastery is None, "Lesson should not have masteryscore"

        # Module test SHOULD have masteryscore=80
        module_test = root.find(".//manifest:item[@identifier='item_m0_test']", ns)
        assert module_test is not None
        test_mastery = module_test.find("adlcp:masteryscore", ns)
        assert test_mastery is not None, "Module test should have masteryscore"
        assert test_mastery.text == "80", f"Expected 80, got {test_mastery.text}"

        # Final test SHOULD have masteryscore=80
        final_test = root.find(".//manifest:item[@identifier='item_final_test']", ns)
        assert final_test is not None
        final_mastery = final_test.find("adlcp:masteryscore", ns)
        assert final_mastery is not None, "Final test should have masteryscore"
        assert final_mastery.text == "80", f"Expected 80, got {final_mastery.text}"

    def test_custom_mastery_score(self) -> None:
        """Verify custom mastery score is applied to all tests."""
        course = CourseStructure(
            title="Custom Mastery Course",
            modules=[Module(title="M1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course, mastery_score=75)
        root = ET.fromstring(xml)

        ns = {
            "manifest": "http://www.imsproject.org/xsd/imscp_rootv1p1p2",
            "adlcp": "http://www.adlnet.org/xsd/adlcp_rootv1p2",
        }

        # All tests should have custom mastery score
        test_mastery = root.find(
            ".//manifest:item[@identifier='item_m0_test']/adlcp:masteryscore", ns
        )
        final_mastery = root.find(
            ".//manifest:item[@identifier='item_final_test']/adlcp:masteryscore", ns
        )

        assert test_mastery is not None and test_mastery.text == "75"
        assert final_mastery is not None and final_mastery.text == "75"


class TestResourceIdentifiers:
    """Test resource section structure."""

    def test_resource_identifiers(self) -> None:
        """Verify resources section contains correct identifiers and hrefs."""
        course = CourseStructure(
            title="Resource Test Course",
            modules=[
                Module(title="M1", lessons=[Lesson(title="L1"), Lesson(title="L2")])
            ],
        )

        xml = generate_manifest(course)
        root = ET.fromstring(xml)

        ns = {"manifest": "http://www.imsproject.org/xsd/imscp_rootv1p1p2"}

        # Check all resources exist with correct hrefs
        resources_expected = [
            ("res_m0_l0", "m0_l0.html"),
            ("res_m0_l1", "m0_l1.html"),
            ("res_m0_test", "m0_test.html"),
            ("res_final_test", "final_test.html"),
            ("res_shared", None),  # Shared asset has no href
        ]

        for res_id, expected_href in resources_expected:
            resource = root.find(f".//manifest:resource[@identifier='{res_id}']", ns)
            assert resource is not None, f"Resource {res_id} not found"

            if expected_href:
                assert resource.get("href") == expected_href, (
                    f"Resource {res_id} href mismatch"
                )

    def test_lesson_resources_sco_type(self) -> None:
        """Verify lesson resources have scormtype='sco'."""
        course = CourseStructure(
            title="SCO Type Test",
            modules=[Module(title="M1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course)
        root = ET.fromstring(xml)

        ns = {
            "manifest": "http://www.imsproject.org/xsd/imscp_rootv1p1p2",
            "adlcp": "http://www.adlnet.org/xsd/adlcp_rootv1p2",
        }

        lesson_res = root.find(".//manifest:resource[@identifier='res_m0_l0']", ns)
        assert lesson_res is not None
        assert (
            lesson_res.get("{http://www.adlnet.org/xsd/adlcp_rootv1p2}scormtype")
            == "sco"
        )

    def test_shared_resources_asset_type(self) -> None:
        """Verify shared resources have scormtype='asset'."""
        course = CourseStructure(
            title="Asset Test",
            modules=[Module(title="M1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course)
        root = ET.fromstring(xml)

        ns = {
            "manifest": "http://www.imsproject.org/xsd/imscp_rootv1p1p2",
            "adlcp": "http://www.adlnet.org/xsd/adlcp_rootv1p2",
        }

        shared_res = root.find(".//manifest:resource[@identifier='res_shared']", ns)
        assert shared_res is not None
        assert (
            shared_res.get("{http://www.adlnet.org/xsd/adlcp_rootv1p2}scormtype")
            == "asset"
        )


class TestOptionalTests:
    """Test has_module_tests and has_final_test flags."""

    def test_no_module_tests_when_disabled(self) -> None:
        """Verify no module test items when has_module_tests=False."""
        course = CourseStructure(
            title="No Module Tests",
            modules=[Module(title="M1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course, has_module_tests=False, has_final_test=True)

        assert "item_m0_test" not in xml
        assert "res_m0_test" not in xml
        assert "item_final_test" in xml  # Final test still present

    def test_no_final_test_when_disabled(self) -> None:
        """Verify no final test item when has_final_test=False."""
        course = CourseStructure(
            title="No Final Test",
            modules=[Module(title="M1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course, has_module_tests=True, has_final_test=False)

        assert "item_final_test" not in xml
        assert "res_final_test" not in xml
        assert "item_m0_test" in xml  # Module test still present

    def test_no_tests_when_both_disabled(self) -> None:
        """Verify only lessons when both test flags are False."""
        course = CourseStructure(
            title="Lessons Only",
            modules=[Module(title="M1", lessons=[Lesson(title="L1")])],
        )

        xml = generate_manifest(course, has_module_tests=False, has_final_test=False)

        assert "item_m0_test" not in xml
        assert "item_final_test" not in xml
        assert "item_m0_l0" in xml  # Lesson still present
        # No mastery scores since no assessments
        assert "masteryscore" not in xml
