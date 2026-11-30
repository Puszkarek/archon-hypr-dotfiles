#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CHROME_CSS="${SCRIPT_DIR}/userChrome.css"
CONTENT_CSS="${SCRIPT_DIR}/userContent.css"

DRY_RUN=false
UNINSTALL=false
ALL_PROFILES=false
ENABLE_PREF=false
TARGET_PROFILE=""

usage() {
  cat <<'EOF'
Usage: apply-theme.sh [OPTIONS]

Symlinks Archon Grid userChrome.css and userContent.css into your Zen Browser profile.

Options:
  --profile <dir|name>  Target a specific profile path or folder name
  --all                 Apply to all profiles listed in profiles.ini
  --enable-pref         Also enable toolkit.legacyUserProfileCustomizations.stylesheets via user.js
  --uninstall           Remove symlinks pointing to this theme (and restore .bak if present)
  --dry-run             Show what would be done without modifying any files
  -h, --help            Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile)
      [[ $# -ge 2 ]] || { echo "Error: --profile requires an argument" >&2; exit 1; }
      TARGET_PROFILE="$2"
      shift 2
      ;;
    --all)
      ALL_PROFILES=true
      shift
      ;;
    --enable-pref)
      ENABLE_PREF=true
      shift
      ;;
    --uninstall)
      UNINSTALL=true
      shift
      ;;
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

for src in "${CHROME_CSS}" "${CONTENT_CSS}"; do
  if [[ ! -f "${src}" ]]; then
    echo "Error: missing source file: ${src}" >&2
    exit 1
  fi
done

find_zen_dir() {
  local candidates=(
    "${XDG_CONFIG_HOME:-${HOME}/.config}/zen"
    "${HOME}/.zen"
    "${HOME}/.var/app/app.zen_browser.zen/.zen"
  )
  local dir
  for dir in "${candidates[@]}"; do
    if [[ -f "${dir}/profiles.ini" ]]; then
      printf '%s\n' "${dir}"
      return 0
    fi
  done
  return 1
}

resolve_default_profile() {
  local ini="$1"
  local zen_dir="$2"

  # 1. Prefer [Install*] Default=... (the live default profile used by Zen)
  local install_default
  install_default="$(awk -F= '
    /^\[Install/ { in_install=1; next }
    /^\[/ { in_install=0; next }
    in_install && $1 == "Default" { sub(/^[^=]*=/, ""); print; exit }
  ' "${ini}")"

  if [[ -n "${install_default}" ]]; then
    if [[ "${install_default}" == /* ]]; then
      printf '%s\n' "${install_default}"
    else
      printf '%s\n' "${zen_dir}/${install_default}"
    fi
    return 0
  fi

  # 2. Fallback to [Profile*] with Default=1
  local profile_default
  profile_default="$(awk -F= '
    function flush_section() {
      if (is_default && path != "") {
        print (is_rel == "0" ? path : zen_dir "/" path)
        found = 1
      }
    }
    /^\[Profile/ { flush_section(); in_prof=1; path=""; is_rel="1"; is_default=0; next }
    /^\[/ { flush_section(); in_prof=0; next }
    in_prof && $1 == "Path" { sub(/^[^=]*=/, ""); path=$0 }
    in_prof && $1 == "IsRelative" { is_rel=$2 }
    in_prof && $1 == "Default" && $2 == "1" { is_default=1 }
    END { if (!found) flush_section() }
  ' zen_dir="${zen_dir}" "${ini}")"

  if [[ -n "${profile_default}" ]]; then
    printf '%s\n' "${profile_default}"
    return 0
  fi

  return 1
}

list_all_profiles() {
  local ini="$1"
  local zen_dir="$2"

  awk -F= '
    function flush_section() {
      if (in_prof && path != "") {
        print (is_rel == "0" ? path : zen_dir "/" path)
      }
    }
    /^\[Profile/ { flush_section(); in_prof=1; path=""; is_rel="1"; next }
    /^\[/ { flush_section(); in_prof=0; next }
    in_prof && $1 == "Path" { sub(/^[^=]*=/, ""); path=$0 }
    in_prof && $1 == "IsRelative" { is_rel=$2 }
    END { flush_section() }
  ' zen_dir="${zen_dir}" "${ini}"
}

link_file() {
  local src="$1"
  local dst="$2"

  if [[ -L "${dst}" && "$(readlink -f "${dst}")" == "$(readlink -f "${src}")" ]]; then
    echo "  [ok] Already linked: ${dst} -> ${src}"
    return 0
  fi

  if [[ -e "${dst}" && ! -L "${dst}" ]]; then
    local backup="${dst}.bak"
    if [[ "${DRY_RUN}" == true ]]; then
      echo "  [dry-run] Would back up ${dst} -> ${backup}"
    else
      mv "${dst}" "${backup}"
      echo "  [backup] Moved existing file to ${backup}"
    fi
  fi

  if [[ "${DRY_RUN}" == true ]]; then
    echo "  [dry-run] Would symlink ${dst} -> ${src}"
  else
    ln -sfn "${src}" "${dst}"
    echo "  [linked] ${dst} -> ${src}"
  fi
}

unlink_file() {
  local src="$1"
  local dst="$2"

  if [[ -L "${dst}" && "$(readlink -f "${dst}")" == "$(readlink -f "${src}")" ]]; then
    if [[ "${DRY_RUN}" == true ]]; then
      echo "  [dry-run] Would remove symlink ${dst}"
    else
      rm "${dst}"
      echo "  [removed] ${dst}"
    fi

    if [[ -f "${dst}.bak" ]]; then
      if [[ "${DRY_RUN}" == true ]]; then
        echo "  [dry-run] Would restore ${dst}.bak -> ${dst}"
      else
        mv "${dst}.bak" "${dst}"
        echo "  [restored] ${dst}.bak -> ${dst}"
      fi
    fi
  else
    echo "  [skip] Not linked to this theme: ${dst}"
  fi
}

enable_stylesheet_pref() {
  local profile_dir="$1"
  local user_js="${profile_dir}/user.js"
  local pref_line='user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);'

  if [[ -f "${user_js}" ]] && grep -Fq 'toolkit.legacyUserProfileCustomizations.stylesheets' "${user_js}"; then
    echo "  [ok] Stylesheet pref already present in ${user_js}"
    return 0
  fi

  if [[ "${DRY_RUN}" == true ]]; then
    echo "  [dry-run] Would append stylesheet pref to ${user_js}"
  else
    printf '\n// Archon Grid theme\n%s\n' "${pref_line}" >> "${user_js}"
    echo "  [pref] Enabled legacy stylesheets in ${user_js}"
  fi
}

process_profile() {
  local profile_dir="$1"
  if [[ ! -d "${profile_dir}" ]]; then
    echo "Warning: profile directory does not exist, skipping: ${profile_dir}" >&2
    return 0
  fi

  local chrome_dir="${profile_dir}/chrome"
  echo "Profile: ${profile_dir}"

  if [[ "${UNINSTALL}" == true ]]; then
    unlink_file "${CHROME_CSS}" "${chrome_dir}/userChrome.css"
    unlink_file "${CONTENT_CSS}" "${chrome_dir}/userContent.css"
    return 0
  fi

  if [[ ! -d "${chrome_dir}" ]]; then
    if [[ "${DRY_RUN}" == true ]]; then
      echo "  [dry-run] Would create ${chrome_dir}"
    else
      mkdir -p "${chrome_dir}"
    fi
  fi

  link_file "${CHROME_CSS}" "${chrome_dir}/userChrome.css"
  link_file "${CONTENT_CSS}" "${chrome_dir}/userContent.css"

  if [[ "${ENABLE_PREF}" == true ]]; then
    enable_stylesheet_pref "${profile_dir}"
  fi
}

PROFILES=()

if [[ -n "${TARGET_PROFILE}" ]]; then
  if [[ -d "${TARGET_PROFILE}" ]]; then
    PROFILES+=("${TARGET_PROFILE}")
  else
    ZEN_DIR="$(find_zen_dir)" || { echo "Error: could not locate Zen Browser profiles.ini" >&2; exit 1; }
    PROFILES+=("${ZEN_DIR}/${TARGET_PROFILE}")
  fi
else
  ZEN_DIR="$(find_zen_dir)" || { echo "Error: could not locate Zen Browser profiles.ini" >&2; exit 1; }
  PROFILES_INI="${ZEN_DIR}/profiles.ini"

  if [[ "${ALL_PROFILES}" == true ]]; then
    while IFS= read -r p; do
      [[ -n "${p}" ]] && PROFILES+=("${p}")
    done < <(list_all_profiles "${PROFILES_INI}" "${ZEN_DIR}")
  else
    DEFAULT_PROFILE="$(resolve_default_profile "${PROFILES_INI}" "${ZEN_DIR}")" || {
      echo "Error: could not determine default Zen profile from ${PROFILES_INI}" >&2
      exit 1
    }
    PROFILES+=("${DEFAULT_PROFILE}")
  fi
fi

for profile in "${PROFILES[@]}"; do
  process_profile "${profile}"
done

if [[ "${UNINSTALL}" == false && "${ENABLE_PREF}" == false && "${DRY_RUN}" == false ]]; then
  echo
  echo "Next: ensure toolkit.legacyUserProfileCustomizations.stylesheets = true in about:config"
  echo "      (or re-run with --enable-pref), then restart Zen Browser."
fi
