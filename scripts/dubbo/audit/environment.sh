#!/usr/bin/env bash
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
mkdir -p "$ROOT/evidence/environment"
OUT="$ROOT/evidence/environment/environment-audit.txt"
exec > >(tee "$OUT") 2>&1

section() { printf '\n[%s]\n' "$1"; }
probe() {
  local label="$1"
  shift
  printf '%s: ' "$label"
  if command -v "$1" >/dev/null 2>&1; then
    "$@" 2>&1 | sed -n '1,12p'
  else
    printf 'NOT_FOUND\n'
  fi
}

printf 'collected_at_utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'timezone=%s\n' "$(date +%Z%z)"
printf 'cwd=%s\n' "$ROOT"

section OS
uname -a
if command -v sw_vers >/dev/null 2>&1; then sw_vers; fi

section CPU
if command -v sysctl >/dev/null 2>&1; then
  sysctl -n machdep.cpu.brand_string 2>/dev/null || true
  printf 'logical_cpu=%s\n' "$(sysctl -n hw.logicalcpu 2>/dev/null || printf unknown)"
  printf 'physical_cpu=%s\n' "$(sysctl -n hw.physicalcpu 2>/dev/null || printf unknown)"
fi

section MEMORY
if command -v sysctl >/dev/null 2>&1; then
  printf 'memory_bytes=%s\n' "$(sysctl -n hw.memsize 2>/dev/null || printf unknown)"
fi
if command -v vm_stat >/dev/null 2>&1; then vm_stat | sed -n '1,12p'; fi

section DISK
df -h "$ROOT"

section GPU
if command -v system_profiler >/dev/null 2>&1; then
  system_profiler SPDisplaysDataType 2>/dev/null | sed -n '1,40p'
elif command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi
else
  printf 'GPU_PROBE_NOT_AVAILABLE\n'
fi

section TOOLCHAIN
probe java java -version
probe javac javac -version
probe maven mvn -version
probe docker docker version
probe docker_compose docker compose version
probe node node --version
probe npm npm --version
probe python3 python3 --version
probe pip3 pip3 --version
probe git git --version
probe curl curl --version
probe ollama ollama --version

section NETWORK
printf 'github_dns: '
if command -v dscacheutil >/dev/null 2>&1; then
  dscacheutil -q host -a name github.com | sed -n '1,4p'
else
  getent hosts github.com 2>/dev/null | sed -n '1,2p' || true
fi
printf 'github_https_status: '
curl -L -sS -o /dev/null --connect-timeout 10 --max-time 20 -w '%{http_code} remote_ip=%{remote_ip} time_total=%{time_total}\n' https://github.com/
printf 'github_api_status: '
curl -L -sS -o /dev/null --connect-timeout 10 --max-time 20 -w '%{http_code} remote_ip=%{remote_ip} time_total=%{time_total}\n' https://api.github.com/rate_limit

section MODEL_ENVIRONMENT_VARIABLE_NAMES
env | cut -d= -f1 | LC_ALL=C sort | grep -E '(^|_)(OPENAI|AZURE_OPENAI|DASHSCOPE|DEEPSEEK|ANTHROPIC|GEMINI|GOOGLE|COHERE|VOYAGE|JINA|HUGGINGFACE|HF|OLLAMA|SILICONFLOW|ZHIPU|MOONSHOT|BAIDU|QWEN)[A-Z0-9_]*$' || printf 'NONE_DETECTED\n'

section CONTAINER_STATE
if command -v docker >/dev/null 2>&1; then
  docker info 2>&1 | sed -n '1,80p'
fi
