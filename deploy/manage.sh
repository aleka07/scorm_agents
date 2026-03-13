#!/usr/bin/env bash
# manage.sh — Operator convenience wrapper for the scorm-agents systemd service.
#
# Usage:
#   ./deploy/manage.sh install   — Install + enable the systemd service
#   ./deploy/manage.sh start     — Start the service
#   ./deploy/manage.sh stop      — Stop the service
#   ./deploy/manage.sh restart   — Restart the service
#   ./deploy/manage.sh status    — Show service status
#   ./deploy/manage.sh logs      — Follow live journal logs
#   ./deploy/manage.sh logs-since <TIME> — Show logs since <TIME> (e.g. "1 hour ago")
#   ./deploy/manage.sh uninstall — Stop, disable, and remove the service

set -euo pipefail

SERVICE_NAME="scorm-agents"
SERVICE_FILE="${SERVICE_NAME}.service"

# Resolve paths relative to this script's location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_SRC="${SCRIPT_DIR}/${SERVICE_FILE}"
ENV_SRC="${SCRIPT_DIR}/${SERVICE_NAME}.env.example"
PROJECT_DIR="$(dirname "${SCRIPT_DIR}")"
SYSTEMD_DEST="/etc/systemd/system/${SERVICE_FILE}"

usage() {
    cat <<EOF
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 SCORM Agents — Service Manager
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Usage: $(basename "$0") <command>

Commands:
  install      Install and enable the systemd service
  start        Start the service
  stop         Stop the service
  restart      Restart the service
  status       Show current service status
  logs         Follow live journal logs (Ctrl+C to stop)
  logs-since   Show logs since a time, e.g. "1 hour ago"
  uninstall    Stop, disable, and remove the service

Examples:
  $(basename "$0") install
  $(basename "$0") logs
  $(basename "$0") logs-since "2024-01-01 12:00"

EOF
}

cmd_install() {
    echo "── Installing ${SERVICE_NAME} ──"

    # Check that the service file exists next to this script
    if [[ ! -f "${SERVICE_SRC}" ]]; then
        echo "ERROR: ${SERVICE_SRC} not found."
        exit 1
    fi

    # Copy .env.example → project .env (if .env doesn't already exist)
    if [[ ! -f "${PROJECT_DIR}/.env" ]]; then
        if [[ -f "${ENV_SRC}" ]]; then
            cp "${ENV_SRC}" "${PROJECT_DIR}/.env"
            echo "✓ Created ${PROJECT_DIR}/.env from template"
            echo "  ⚠ EDIT .env and fill in SCORM_TELEGRAM_BOT_TOKEN and other secrets!"
        fi
    else
        echo "✓ .env already exists — skipping copy"
    fi

    # Copy service file and enable
    sudo cp "${SERVICE_SRC}" "${SYSTEMD_DEST}"
    echo "✓ Copied service file → ${SYSTEMD_DEST}"

    sudo systemctl daemon-reload
    echo "✓ Systemd daemon reloaded"

    sudo systemctl enable "${SERVICE_NAME}"
    echo "✓ Service enabled (will start on boot)"

    echo ""
    echo "Next steps:"
    echo "  1. Edit ${PROJECT_DIR}/.env with your secrets"
    echo "  2. Run: $(basename "$0") start"
    echo ""
}

cmd_start() {
    echo "Starting ${SERVICE_NAME}..."
    sudo systemctl start "${SERVICE_NAME}"
    echo "✓ Started. Check status with: $(basename "$0") status"
}

cmd_stop() {
    echo "Stopping ${SERVICE_NAME}..."
    sudo systemctl stop "${SERVICE_NAME}"
    echo "✓ Stopped."
}

cmd_restart() {
    echo "Restarting ${SERVICE_NAME}..."
    sudo systemctl restart "${SERVICE_NAME}"
    echo "✓ Restarted. Check status with: $(basename "$0") status"
}

cmd_status() {
    systemctl status "${SERVICE_NAME}" --no-pager || true
}

cmd_logs() {
    journalctl -u "${SERVICE_NAME}" -f
}

cmd_logs_since() {
    local since="${1:-}"
    if [[ -z "${since}" ]]; then
        echo "Usage: $(basename "$0") logs-since <TIME>"
        echo "Example: $(basename "$0") logs-since \"1 hour ago\""
        exit 1
    fi
    journalctl -u "${SERVICE_NAME}" --since "${since}" --no-pager
}

cmd_uninstall() {
    echo "── Uninstalling ${SERVICE_NAME} ──"

    sudo systemctl stop "${SERVICE_NAME}" 2>/dev/null || true
    echo "✓ Service stopped"

    sudo systemctl disable "${SERVICE_NAME}" 2>/dev/null || true
    echo "✓ Service disabled"

    if [[ -f "${SYSTEMD_DEST}" ]]; then
        sudo rm "${SYSTEMD_DEST}"
        echo "✓ Removed ${SYSTEMD_DEST}"
    fi

    sudo systemctl daemon-reload
    echo "✓ Systemd daemon reloaded"

    echo ""
    echo "Service uninstalled. Your .env and data files are untouched."
    echo ""
}

# ── Main dispatch ────────────────────────────────────────────────────
case "${1:-}" in
    install)    cmd_install ;;
    start)      cmd_start ;;
    stop)       cmd_stop ;;
    restart)    cmd_restart ;;
    status)     cmd_status ;;
    logs)       cmd_logs ;;
    logs-since) shift; cmd_logs_since "$@" ;;
    uninstall)  cmd_uninstall ;;
    --help|-h|"")
        usage
        ;;
    *)
        echo "Unknown command: $1"
        echo ""
        usage
        exit 1
        ;;
esac
