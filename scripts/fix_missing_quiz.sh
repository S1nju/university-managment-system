#!/usr/bin/env bash
# ==============================================================================
# Runner script to fix Odoo MissingError for school.quiz (e.g. ID 10)
# Usage:
#   ./scripts/fix_missing_quiz.sh          (fixes all databases: amine & amine3232)
#   ./scripts/fix_missing_quiz.sh amine    (fixes only local amine database)
#   ./scripts/fix_missing_quiz.sh amine3232(fixes only amine3232 database)
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DB_ARG="${1:-all}"

echo "🚀 تشغيل سكربت معالجة سجلات الاختبارات المفقودة (MissingError)..."

docker exec -i mahara-school-odoo python3 - --db "$DB_ARG" < "$SCRIPT_DIR/fix_missing_quiz.py"

echo ""
echo "✅ اكتملت المعالجة بنجاح!"
