#!/bin/sh
set -eu
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
TOOLS="$ROOT/.tools"
PGDIR="$TOOLS/postgres"
DATA="$ROOT/.local/pgdata"
LOG="$ROOT/.local/postgres.log"
PORT="${CHEMSTOCK_DB_PORT:-5432}"

mkdir -p "$TOOLS" "$ROOT/.local"

if [ ! -x "$PGDIR/bin/initdb" ]; then
  JAR="$TOOLS/postgres.jar"
  if [ ! -f "$JAR" ]; then
    echo "Missing $JAR"
    exit 1
  fi
  rm -rf "$TOOLS/pg-extract"
  mkdir -p "$TOOLS/pg-extract"
  unzip -q -o "$JAR" -d "$TOOLS/pg-extract"
  archive="$(find "$TOOLS/pg-extract" -type f \( -name '*.txz' -o -name '*.tar.xz' -o -name '*.tgz' -o -name '*.tar.gz' \) | head -1)"
  if [ -z "$archive" ]; then
    echo "PostgreSQL archive not found inside the jar"
    find "$TOOLS/pg-extract" -maxdepth 3 -type f | head
    exit 1
  fi
  mkdir -p "$PGDIR"
  tar -xf "$archive" -C "$PGDIR" --strip-components=0
  if [ ! -x "$PGDIR/bin/initdb" ]; then
    nested="$(find "$PGDIR" -type f -name initdb | head -1)"
    if [ -n "$nested" ]; then
      PGDIR="$(CDPATH= cd -- "$(dirname "$nested")/.." && pwd)"
    fi
  fi
fi

INITDB="$(find "$PGDIR" "$TOOLS/pg-extract" -type f -name initdb 2>/dev/null | head -1)"
if [ -z "$INITDB" ]; then
  echo "initdb binary not found"
  exit 1
fi
BIN="$(dirname "$INITDB")"

if [ ! -f "$DATA/PG_VERSION" ]; then
  printf '%s\n' chemstock > "$ROOT/.local/pgpass"
  "$INITDB" -D "$DATA" -U chemstock --pwfile="$ROOT/.local/pgpass" --auth=scram-sha-256 --encoding=UTF8 --locale=C
fi

if ! "$BIN/pg_ctl" -D "$DATA" status >/dev/null 2>&1; then
  "$BIN/pg_ctl" -D "$DATA" -l "$LOG" -o "-p $PORT -h 127.0.0.1 -k $ROOT/.local" start
fi

PY="$ROOT/backend/.venv/bin/python"
if [ ! -x "$PY" ]; then
  PY="$(command -v python3)"
fi
if "$PY" -c "import sqlalchemy" >/dev/null 2>&1; then
"$PY" - <<'PY'
import os
from sqlalchemy import create_engine, text
url = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://chemstock:chemstock@127.0.0.1:5432/chemstock",
)
admin = url.rsplit("/", 1)[0] + "/postgres"
name = url.rsplit("/", 1)[-1]
engine = create_engine(admin, isolation_level="AUTOCOMMIT")
with engine.connect() as connection:
    exists = connection.execute(
        text("SELECT 1 FROM pg_database WHERE datname = :name"),
        {"name": name},
    ).scalar()
    if not exists:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
engine.dispose()
PY
fi

echo "PostgreSQL ready on 127.0.0.1:$PORT"
