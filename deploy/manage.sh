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
#   ./deploy/manage.sh kill-others  — Kill all rogue bot processes (keep systemd service)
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
  check        Check that exactly one bot instance is running
  logs         Follow live journal logs (Ctrl+C to stop)
  logs-since   Show logs since a time, e.g. "1 hour ago"
  kill-others  Kill all rogue bot processes outside systemd (fixes TelegramConflictError)
  uninstall    Stop, disable, and remove the service

Examples:
  $(basename "$0") install
  $(basename "$0") logs
  $(basename "$0") logs-since "2024-01-01 12:00"

EOF
}

ensure_runtime_dirs() {
    mkdir -p "${PROJECT_DIR}/data" "${PROJECT_DIR}/output" "${HOME}/.cache"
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

    ensure_runtime_dirs
    echo "✓ Runtime directories ready"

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
    ensure_runtime_dirs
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
    ensure_runtime_dirs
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

cmd_check() {
    local svc_pid
    svc_pid=$(systemctl show -p MainPID --value "${SERVICE_NAME}" 2>/dev/null || echo "0")

    echo "── ${SERVICE_NAME} process check ──"

    # Systemd service state
    local svc_state
    svc_state=$(systemctl is-active "${SERVICE_NAME}" 2>/dev/null || echo "inactive")
    if [[ "${svc_state}" == "active" ]]; then
        echo "✓ systemd service: active (PID ${svc_pid})"
    else
        echo "✗ systemd service: ${svc_state}"
    fi

    # Count all matching python processes (including rogue ones)
    local pids
    mapfile -t pids < <(pgrep -f "scorm_agents.bot" 2>/dev/null || true)
    local count=${#pids[@]}

    if [[ ${count} -eq 0 ]]; then
        echo "✗ No bot processes found — service may have crashed"
        exit 1
    elif [[ ${count} -eq 1 ]]; then
        echo "✓ Exactly 1 bot process running (PID ${pids[0]})"
    else
        echo "⚠ WARNING: ${count} bot processes running — possible TelegramConflictError!"
        echo "  PIDs:"
        for pid in "${pids[@]}"; do
            if [[ "${pid}" == "${svc_pid}" ]]; then
                echo "    PID ${pid}  ← managed by systemd"
            else
                echo "    PID ${pid}  ← ROGUE (use kill-others to remove)"
            fi
        done
        exit 1
    fi
}

cmd_kill_others() {
    # Find the PID managed by systemd
    local svc_pid
    svc_pid=$(systemctl show -p MainPID --value "${SERVICE_NAME}" 2>/dev/null || echo "0")

    # Find all other python processes running the bot
    local killed=0
    while IFS= read -r line; do
        local pid
        pid=$(echo "${line}" | awk '{print $1}')
        if [[ "${pid}" == "${svc_pid}" ]] || [[ -z "${pid}" ]]; then
            continue
        fi
        echo "  Killing rogue bot process PID ${pid}..."
        kill "${pid}" 2>/dev/null && killed=$((killed + 1)) || true
    done < <(pgrep -a -f "scorm_agents.bot" | grep -v grep)

    if [[ ${killed} -eq 0 ]]; then
        echo "✓ No rogue processes found (systemd service PID=${svc_pid} is the only one)."
    else
        echo "✓ Killed ${killed} rogue process(es). Systemd service (PID=${svc_pid}) kept running."
    fi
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
    check)      cmd_check ;;
    logs)       cmd_logs ;;
    logs-since)   shift; cmd_logs_since "$@" ;;
    kill-others)  cmd_kill_others ;;
    uninstall)    cmd_uninstall ;;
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
