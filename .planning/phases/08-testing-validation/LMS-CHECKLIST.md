# Chamilo LMS Validation Checklist

**Test Document:** `Цифровой двойник и OpenEgiz` (Russian)  
**Generated Package:** `[To be filled after E2E test execution]`  
**Date:** ___________  
**Tester:** ___________  
**Chamilo Version:** ___________

---

## Overview

This checklist provides step-by-step manual verification steps for testing SCORM 1.2 packages with separate SCOs (Sharable Content Objects) in Chamilo LMS. The test validates:

1. Package import without errors
2. Lesson SCOs display without internal navigation (relying on LMS navigation)
3. Module Test SCOs with 10 questions (5 MCQ + 3 True/False + 2 Matching)
4. Final Test SCO with 20 questions from all modules
5. SCORM API tracking for scores and completion status
6. 80% mastery score threshold for passing assessments

**Requirements Validated:** TEST-11, SCO-01, SCO-02, SCO-03, SCO-04, SCO-05, SCO-06

---

## 1. Package Import

### Pre-requisites
- [ ] Chamilo LMS admin access
- [ ] SCORM package ZIP file generated from test document
- [ ] Course shell created for testing

### Import Steps
- [ ] Log into Chamilo LMS as admin/instructor
- [ ] Navigate to target course
- [ ] Go to "Learning Path" or "SCORM" section
- [ ] Click "Import SCORM package"
- [ ] Upload the generated ZIP file
- [ ] Wait for import to complete (check progress indicator)

### Import Validation
- [ ] SCORM ZIP imports without errors
- [ ] Import log shows no critical errors
- [ ] Import log shows no missing resource errors
- [ ] All SCOs appear in course outline:
  - [ ] Module 1 Lesson 1 (M1-L1) — content SCO
  - [ ] Module 1 Lesson 2 (M1-L2) — content SCO
  - [ ] Module 1 Test (M1-TEST) — assessment SCO with masteryscore
  - [ ] Additional modules if present (M2-L1, M2-L2, M2-TEST...)
  - [ ] Final Test (FINAL-TEST) — comprehensive assessment SCO

### Course Structure Verification
- [ ] Course structure matches intended hierarchy
- [ ] Lessons are nested under their respective modules
- [ ] Module tests appear after lessons within each module
- [ ] Final test appears at course level (after all modules)
- [ ] No duplicate SCOs in course outline

---

## 2. Lesson SCO Validation

### Navigation Testing
- [ ] Open Lesson 1.1 (M1-L1) from course outline
- [ ] Verify lesson content displays correctly
- [ ] Verify NO prev/next buttons in content area
- [ ] Verify NO internal navigation bar in lesson
- [ ] Verify LMS-provided navigation is available (if Chamilo provides it)
- [ ] Verify lesson relies on LMS navigation per TMPL-01, TMPL-03

### Completion Tracking
- [ ] Scroll through entire lesson content
- [ ] Verify any embedded assessments render correctly
- [ ] Complete lesson content
- [ ] Exit lesson (use LMS navigation to return to course outline)
- [ ] Verify lesson status saved (check if Chamilo shows completion indicator)
- [ ] Re-open lesson from course outline
- [ ] Verify lesson resumes at beginning (or last position if Chamilo supports bookmarking)

### Multiple Lessons
- [ ] Open Lesson 1.2 (M1-L2)
- [ ] Verify content different from Lesson 1.1
- [ ] Verify same navigation pattern (no internal nav)
- [ ] Complete Lesson 1.2

---

## 3. Module Test SCO Validation

### Test Display
- [ ] Open Module 1 Test from course outline
- [ ] Verify test page loads without errors
- [ ] Verify test header displays correctly
- [ ] Verify instructions visible including mastery score (80%)

### Question Validation
- [ ] Verify exactly 10 questions displayed on single page
- [ ] Verify question numbers 1-10 are visible
- [ ] Verify question type distribution:
  - [ ] 5 Multiple Choice Questions (MCQ) with A, B, C, D options
  - [ ] 3 True/False questions with True/False buttons
  - [ ] 2 Matching questions with left/right pair selections
- [ ] Verify all questions are answered on same page (no page navigation between questions)

### Answer Selection
- [ ] Select answers for all 10 questions
- [ ] Verify MCQ radio buttons work (only one selectable per question)
- [ ] Verify True/False buttons highlight when selected
- [ ] Verify Matching dropdowns allow selection
- [ ] Verify Submit button enables when all questions answered

### Score Calculation
- [ ] Submit test with various answer combinations:
  - [ ] 8/10 correct answers (80%) → should PASS
  - [ ] 7/10 correct answers (70%) → should FAIL
  - [ ] 10/10 correct answers (100%) → should PASS
- [ ] Verify score displayed immediately after submission
- [ ] Verify pass/fail status displayed correctly
- [ ] Verify correct answers indicated with green/✓ markers
- [ ] Verify incorrect answers indicated with red/✗ markers

### Gradebook Integration
- [ ] Navigate to Chamilo gradebook/scores section
- [ ] Verify Module 1 Test score recorded
- [ ] Verify score matches test result
- [ ] Verify timestamp recorded

### SCORM Status
- [ ] Check if Chamilo shows SCORM status indicators:
  - [ ] Lesson status: "completed" after viewing
  - [ ] Test status: "passed" or "failed" after submission
  - [ ] Raw score: correct percentage displayed

---

## 4. Final Test SCO Validation

### Test Display
- [ ] Open Final Test from course outline (appears at course level)
- [ ] Verify test page loads without errors
- [ ] Verify comprehensive test header
- [ ] Verify instructions mention all modules

### Question Validation
- [ ] Verify exactly 20 questions displayed on single page
- [ ] Verify question numbers 1-20 are visible
- [ ] Verify questions come from all modules (content distribution)
- [ ] Verify question type distribution:
  - [ ] 10 Multiple Choice Questions (MCQ)
  - [ ] 6 True/False questions
  - [ ] 4 Matching questions

### Score Calculation
- [ ] Answer all 20 questions
- [ ] Submit test
- [ ] Verify: Pass at 16/20 correct (80%)
- [ ] Verify: Fail below 16/20 correct (<80%)
- [ ] Verify score breakdown shown (correct/total)

### Comprehensive Assessment
- [ ] Verify questions span multiple modules (not just one)
- [ ] Verify question difficulty appropriate for final assessment
- [ ] Verify gradebook records Final Test separately from Module Tests

---

## 5. SCORM API Verification (Browser DevTools)

### Setup
- [ ] Open Chrome/Firefox DevTools (F12)
- [ ] Navigate to Console tab
- [ ] Clear console output
- [ ] Optionally switch to Network tab to see SCORM API calls

### LMS Initialize
- [ ] Open any lesson or test
- [ ] In Console, verify `LMSInitialize()` called
- [ ] Check for `cmi.core.student_name` populated
- [ ] Check for `cmi.core.student_id` populated

### Interaction Tracking
- [ ] Open Module 1 Test
- [ ] Answer a question
- [ ] In Console, verify `cmi.interactions.n.id` set
- [ ] Verify `cmi.interactions.n.type` set (choice, true-false, matching)
- [ ] Verify `cmi.interactions.n.student_response` captures answer
- [ ] Verify `cmi.interactions.n.result` set (correct/wrong)

### Score Reporting
- [ ] Submit a test
- [ ] Verify `cmi.core.score.raw` populated with score value
- [ ] Verify `cmi.core.score.max` = 100
- [ ] Verify `cmi.core.score.min` = 0 (or not set)

### Status Updates
- [ ] Complete a lesson
- [ ] Verify `cmi.core.lesson_status` = "completed"
- [ ] Pass a test
- [ ] Verify `cmi.core.lesson_status` = "passed"
- [ ] Fail a test
- [ ] Verify `cmi.core.lesson_status` = "failed"

### Mastery Score Check
- [ ] Verify `cmi.student_data.mastery_score` = 80 (or 80%)
- [ ] Compare mastery score against raw score for pass/fail determination

### API Call Verification
- [ ] Open Network tab
- [ ] Filter for "scorm" or "api" if possible
- [ ] Verify SCORM API calls being made:
  - [ ] `Initialize` on SCO load
  - [ ] `SetValue` for interactions and scores
  - [ ] `GetValue` for student data
  - [ ] `Terminate` on SCO exit

---

## 6. Integration Validation

### Data Consistency
- [ ] Complete entire course (all lessons and tests)
- [ ] Verify all scores recorded in gradebook
- [ ] Verify no data loss between SCOs
- [ ] Verify session persistence across SCO transitions

### Navigation Flow
- [ ] Test natural flow: Lesson 1.1 → Lesson 1.2 → Module 1 Test
- [ ] Verify LMS navigation works between SCOs
- [ ] Verify completion status carries forward
- [ ] Test jumping: Go directly to Final Test without completing modules
- [ ] Verify if Chamilo enforces prerequisites (if configured)

### Re-attempt Behavior
- [ ] Re-open completed lesson
- [ ] Verify status remains "completed"
- [ ] Re-attempt Module Test (if Chamilo allows)
- [ ] Verify new score recorded (or highest score kept per Chamilo settings)

---

## 7. Sign-off

### Summary
- [ ] All automated E2E tests passed (pytest tests/e2e/)
- [ ] All manual checks in this checklist completed
- [ ] No critical issues found

### Issues Documented
*Document any issues found during testing:*

| Issue | Severity | Description | Steps to Reproduce |
|-------|----------|-------------|-------------------|
| | | | |
| | | | |
| | | | |

### Tester Sign-off

**Tester Name:** _________________________________

**Date Completed:** _________________________________

**Signature:** _________________________________

**Overall Result:** ☐ PASS  ☐ PASS WITH MINOR ISSUES  ☐ FAIL

---

## Appendix A: Expected SCO Structure

### Expected Manifest Identifiers
```
organization (org_default)
├── module_0 (grouping container, no identifierref)
│   ├── item_m0_l0 → res_m0_l0 (lesson SCO)
│   ├── item_m0_l1 → res_m0_l1 (lesson SCO)
│   └── item_m0_test → res_m0_test (module test SCO, has masteryscore)
├── module_1 (grouping container, if present)
│   ├── item_m1_l0 → res_m1_l0
│   ├── item_m1_l1 → res_m1_l1
│   └── item_m1_test → res_m1_test
└── item_final_test → res_final_test (final test SCO, has masteryscore)
```

### Expected ZIP File Structure
```
scorm_package.zip
├── imsmanifest.xml
├── scorm_api.js
├── style.css
├── m0_l0.html        # Module 0, Lesson 0 (content SCO)
├── m0_l1.html        # Module 0, Lesson 1 (content SCO)
├── m0_test.html      # Module 0 Test (assessment SCO)
├── m1_l0.html        # Module 1, Lesson 0 (if present)
├── m1_l1.html        # Module 1, Lesson 1 (if present)
├── m1_test.html      # Module 1 Test (if present)
└── final_test.html   # Final comprehensive test
```

---

## Appendix B: DevTools Screenshot Guide

### Capturing SCORM API Calls

1. **Open DevTools:** Press F12 (Chrome/Firefox)
2. **Console Tab:** Look for SCORM initialization messages
3. **Network Tab:** Filter for "scorm" to see API calls
4. **Elements Tab:** Inspect question cards and answer elements

### Key Console Commands

```javascript
// Check SCORM initialization
API_1484_11  // or API (SCORM 1.2)

// Get current score
cmi.core.score.raw

// Get lesson status
cmi.core.lesson_status

// Get mastery score
cmi.student_data.mastery_score
```

### Expected Console Output (Example)
```
SCORM.init() called
SCORM.setInteraction(0, "q_0", "choice", "A", "correct")
SCORM.setScore(80, 100)
SCORM.setStatus("passed")
SCORM.finish() called
```

---

## Appendix C: Test Document Reference

**Document:** `/home/gx10-5/projects/scorm_agents/input/Цифровой двойник и OpenEgiz.docx`

**Content Summary:**
- Russian language corporate document
- Sufficient content for 2-3 modules
- Expected to generate 18-30 questions per lesson
- Topics cover digital twin technology and OpenEgiz platform

**Expected Generation Output:**
- 1-2 modules with 2-3 lessons each
- Module tests: 10 questions each (5 MCQ + 3 TF + 2 Matching)
- Final test: 20 questions (10 MCQ + 6 TF + 4 Matching)
- All tests use 80% mastery threshold

---

*Checklist Version: 1.0*  
*Last Updated: 2026-04-03*  
*Requirements: TEST-11, SCO-01 through SCO-06*
