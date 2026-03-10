/**
 * SCORM 1.2 API Wrapper
 * ---------------------
 * A self-contained SCORM 1.2 JavaScript adapter for SCO pages.
 *
 * Provides:
 *   - All 8 mandatory SCORM 1.2 API functions
 *   - Automatic LMS API discovery (window.parent / window.opener)
 *   - Convenience helpers for common operations
 *   - Graceful standalone fallback (console logging when no LMS present)
 *
 * Usage:
 *   Include this script in your SCO HTML, then call:
 *     SCORM.init();
 *     SCORM.setScore(85, 100);
 *     SCORM.setStatus("completed");
 *     SCORM.finish();
 */

var SCORM = (function () {
    "use strict";

    // ── Private State ──────────────────────────────────────────────────────────

    var _api = null;
    var _initialized = false;
    var _standalone = false; // true when no LMS is detected

    // ── API Discovery ──────────────────────────────────────────────────────────

    /**
     * Walk up the frame/opener chain looking for the SCORM 1.2 API object.
     * The SCORM spec says the API object is exposed as `window.API`.
     *
     * @param {Window} win - Starting window to search from.
     * @returns {object|null} The SCORM API object, or null.
     */
    function _findAPI(win) {
        var attempts = 0;
        var maxAttempts = 500; // prevent infinite loops in deep frame nesting

        // Walk up parent frames
        while (
            win.API == null &&
            win.parent != null &&
            win.parent !== win &&
            attempts < maxAttempts
        ) {
            attempts++;
            win = win.parent;
        }

        if (win.API != null) {
            return win.API;
        }

        return null;
    }

    /**
     * Locate the LMS API object by checking parent frames, then opener.
     *
     * @returns {object|null} The SCORM API object, or null.
     */
    function _getAPI() {
        var api = _findAPI(window);

        // If not found in parents, try window.opener chain
        if (api == null && window.opener != null && window.opener !== window) {
            api = _findAPI(window.opener);
        }

        return api;
    }

    // ── Helper: safe API call ──────────────────────────────────────────────────

    function _call(fn, args) {
        if (_standalone) {
            console.log("[SCORM Standalone] " + fn + "(" + Array.prototype.slice.call(args).join(", ") + ")");
            // Return sensible defaults for standalone mode
            if (fn === "LMSInitialize" || fn === "LMSFinish" || fn === "LMSCommit") return "true";
            if (fn === "LMSSetValue") return "true";
            if (fn === "LMSGetValue") return "";
            if (fn === "LMSGetLastError") return "0";
            if (fn === "LMSGetErrorString") return "No error";
            if (fn === "LMSGetDiagnostic") return "";
            return "";
        }

        if (_api == null) {
            console.warn("[SCORM] API not available. Call SCORM.init() first.");
            return "";
        }

        try {
            return _api[fn].apply(_api, args);
        } catch (e) {
            console.error("[SCORM] Error calling " + fn + ":", e);
            return "";
        }
    }

    // ── 8 Mandatory SCORM 1.2 API Functions ────────────────────────────────────

    /**
     * Initialize communication with the LMS.
     * Must be called before any other SCORM calls.
     *
     * @returns {string} "true" on success, "false" on failure
     */
    function LMSInitialize() {
        return _call("LMSInitialize", [""]);
    }

    /**
     * Terminate communication with the LMS.
     * Should be called when the SCO is closed or navigated away from.
     *
     * @returns {string} "true" on success, "false" on failure
     */
    function LMSFinish() {
        _initialized = false;
        return _call("LMSFinish", [""]);
    }

    /**
     * Get a value from the LMS data model.
     *
     * @param {string} key - The CMI data model element (e.g., "cmi.core.student_name")
     * @returns {string} The value, or "" on error
     */
    function LMSGetValue(key) {
        return _call("LMSGetValue", [key]);
    }

    /**
     * Set a value in the LMS data model.
     *
     * @param {string} key - The CMI data model element (e.g., "cmi.core.score.raw")
     * @param {string} value - The value to set
     * @returns {string} "true" on success, "false" on failure
     */
    function LMSSetValue(key, value) {
        return _call("LMSSetValue", [key, String(value)]);
    }

    /**
     * Persist any pending data to the LMS.
     *
     * @returns {string} "true" on success, "false" on failure
     */
    function LMSCommit() {
        return _call("LMSCommit", [""]);
    }

    /**
     * Get the error code for the last LMS operation.
     *
     * @returns {string} Error code (e.g., "0" for no error)
     */
    function LMSGetLastError() {
        return _call("LMSGetLastError", []);
    }

    /**
     * Get a human-readable description for an error code.
     *
     * @param {string} code - The error code
     * @returns {string} Error description
     */
    function LMSGetErrorString(code) {
        return _call("LMSGetErrorString", [code]);
    }

    /**
     * Get diagnostic information for an error code.
     *
     * @param {string} code - The error code
     * @returns {string} Diagnostic information
     */
    function LMSGetDiagnostic(code) {
        return _call("LMSGetDiagnostic", [code]);
    }

    // ── Convenience Helpers ────────────────────────────────────────────────────

    /**
     * Initialize the SCORM API. Discovers the LMS automatically.
     * Falls back to standalone mode if no LMS is found.
     */
    function init() {
        _api = _getAPI();

        if (_api == null) {
            console.warn("[SCORM] No LMS detected — running in standalone preview mode.");
            _standalone = true;
        }

        LMSInitialize();
        _initialized = true;

        // Set initial status to incomplete
        LMSSetValue("cmi.core.lesson_status", "incomplete");
        LMSCommit();
    }

    /**
     * Set the score for the current SCO.
     *
     * @param {number} raw - The learner's raw score
     * @param {number} max - The maximum possible score
     */
    function setScore(raw, max) {
        LMSSetValue("cmi.core.score.raw", String(raw));
        LMSSetValue("cmi.core.score.max", String(max));
        LMSSetValue("cmi.core.score.min", "0");
        LMSCommit();
    }

    /**
     * Set the lesson status.
     *
     * @param {string} status - One of: "passed", "completed", "failed", "incomplete", "browsed", "not attempted"
     */
    function setStatus(status) {
        LMSSetValue("cmi.core.lesson_status", status);
        LMSCommit();
    }

    /**
     * Record an interaction (question response).
     *
     * @param {number} n - Interaction index (0-based)
     * @param {string} id - Unique interaction identifier
     * @param {string} type - Interaction type (e.g., "choice", "true-false", "matching")
     * @param {string} response - Learner's response
     * @param {string} result - "correct" or "wrong"
     */
    function setInteraction(n, id, type, response, result) {
        var prefix = "cmi.interactions." + n;
        LMSSetValue(prefix + ".id", id);
        LMSSetValue(prefix + ".type", type);
        LMSSetValue(prefix + ".student_response", response);
        LMSSetValue(prefix + ".result", result);
        LMSCommit();
    }

    /**
     * Finish the SCORM session. Call on page unload.
     */
    function finish() {
        if (_initialized) {
            LMSFinish();
        }
    }

    // ── Public API ─────────────────────────────────────────────────────────────

    return {
        // Core SCORM 1.2
        LMSInitialize: LMSInitialize,
        LMSFinish: LMSFinish,
        LMSGetValue: LMSGetValue,
        LMSSetValue: LMSSetValue,
        LMSCommit: LMSCommit,
        LMSGetLastError: LMSGetLastError,
        LMSGetErrorString: LMSGetErrorString,
        LMSGetDiagnostic: LMSGetDiagnostic,

        // Convenience
        init: init,
        setScore: setScore,
        setStatus: setStatus,
        setInteraction: setInteraction,
        finish: finish
    };
})();
