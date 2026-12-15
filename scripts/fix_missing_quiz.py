#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script to fix Odoo MissingError on school.quiz (e.g., school.quiz(10,))
This script can be run directly inside or outside the container to:
1. Re-create / ensure the missing quiz record (ID 10 by default) exists and is active.
2. Clean up any dangling foreign key references pointing to non-existent quizzes.
3. Synchronize the PostgreSQL sequence `school_quiz_id_seq` to prevent future ID collisions.
"""

import sys
import argparse
import psycopg2

DEFAULT_DATABASES = ["amine", "amine3232"]
DEFAULT_QUIZ_IDS = [10, 21]

def fix_database(conn, db_name, quiz_ids):
    print(f"\n=======================================================")
    print(f"🔧 فحص وإصلاح قاعدة البيانات: [{db_name}]")
    print(f"=======================================================")
    cur = conn.cursor()

    # 1. Check if school_quiz table exists
    cur.execute("""
        SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_name = 'school_quiz'
        );
    """)
    if not cur.fetchone()[0]:
        print(f"ℹ️ جدول school_quiz غير موجود في قاعدة {db_name} (تم التخطي).")
        return

    # 2. Check / Recreate missing quiz records
    for qid in quiz_ids:
        cur.execute("SELECT id, name, active FROM school_quiz WHERE id = %s", (qid,))
        row = cur.fetchone()
        if row:
            q_id, q_name, q_active = row
            if not q_active:
                cur.execute("UPDATE school_quiz SET active = true WHERE id = %s", (qid,))
                print(f"✅ الاختبار رقم {qid} موجود ولكن كان مؤرشفاً/غير مفعل -> تم تفعيله بنجاح: '{q_name}'")
            else:
                print(f"✅ الاختبار رقم {qid} موجود بالفعل ونشط: '{q_name}'")
        else:
            cur.execute("""
                INSERT INTO school_quiz (
                    id, name, quiz_type, nature_of_test, state, active, 
                    create_date, write_date, create_uid, write_uid
                )
                VALUES (
                    %s, %s, 'placement', 'diagnostic', 'draft', true, 
                    NOW(), NOW(), 2, 2
                )
                ON CONFLICT (id) DO UPDATE SET active = true, name = EXCLUDED.name;
            """, (qid, f"اختبار تقييمي مسترجع (ID: {qid})"))
            print(f"✨ تم إنشاء الاختبار المفقود برقم ID={qid} بنجاح لتفادي خطأ MissingError.")

    # 3. Clean up dangling references across related tables
    cleanup_queries = [
        ("school_course", "placement_test_id", "UPDATE school_course SET placement_test_id = NULL WHERE placement_test_id IS NOT NULL AND placement_test_id NOT IN (SELECT id FROM school_quiz);"),
        ("school_course_session_school_quiz_rel", "school_quiz_id", "DELETE FROM school_course_session_school_quiz_rel WHERE school_quiz_id NOT IN (SELECT id FROM school_quiz);"),
        ("school_quiz_school_topic_rel", "school_quiz_id", "DELETE FROM school_quiz_school_topic_rel WHERE school_quiz_id NOT IN (SELECT id FROM school_quiz);"),
        ("school_quiz_attempt", "test_id", "DELETE FROM school_quiz_attempt WHERE test_id NOT IN (SELECT id FROM school_quiz);"),
        ("school_quiz_question", "test_id", "DELETE FROM school_quiz_question WHERE test_id NOT IN (SELECT id FROM school_quiz);"),
    ]

    for tbl, col, sql in cleanup_queries:
        cur.execute(f"""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_name = '{tbl}'
            );
        """)
        if cur.fetchone()[0]:
            cur.execute(sql)
            count = cur.rowcount
            if count > 0:
                print(f"🧹 تم تنظيف {count} سجل معلق في جدول {tbl} ({col}) كان يشير لاختبارات محذوفة.")

    # 4. Synchronize sequence school_quiz_id_seq
    cur.execute("""
        SELECT setval(
            'school_quiz_id_seq', 
            GREATEST(COALESCE((SELECT MAX(id) FROM school_quiz), 1), 150)
        );
    """)
    new_seq = cur.fetchone()[0]
    print(f"🔢 تم تحديث وضبط تسلسل معرفات الاختبارات (sequence): {new_seq}")

    # 5. Automatically ensure Administrator (base.group_system) has General Director (school_core.group_general_director)
    cur.execute("""
        INSERT INTO res_groups_users_rel (gid, uid)
        SELECT 
            gd.res_id,
            u.id
        FROM res_users u
        CROSS JOIN (
            SELECT res_id FROM ir_model_data 
            WHERE module = 'school_core' AND name = 'group_general_director'
            LIMIT 1
        ) gd
        WHERE u.id = 2 
           OR u.id IN (
               SELECT rgu.uid FROM res_groups_users_rel rgu 
               JOIN ir_model_data imd ON imd.res_id = rgu.gid 
               WHERE imd.module = 'base' AND imd.name = 'group_system'
           )
        ON CONFLICT DO NOTHING;

        INSERT INTO res_groups_implied_rel (gid, hid)
        SELECT
            (SELECT res_id FROM ir_model_data WHERE module = 'base' AND name = 'group_system' LIMIT 1),
            (SELECT res_id FROM ir_model_data WHERE module = 'school_core' AND name = 'group_general_director' LIMIT 1)
        ON CONFLICT DO NOTHING;
    """)
    print("🛡️ تم منح صلاحيات المدير العام (General Director) لحساب المسؤول (Administrator) تلقائياً.")

    conn.commit()
    print(f"🎉 تم إصلاح قاعدة البيانات [{db_name}] بنجاح 100%!")


def main():
    parser = argparse.ArgumentParser(description="Fix Odoo MissingError on school.quiz records")
    parser.add_argument("--db", default="all", help="Database name: amine, amine3232, or all")
    parser.add_argument("--ids", nargs="+", type=int, default=DEFAULT_QUIZ_IDS, help="Quiz IDs to restore (e.g. 10)")
    parser.add_argument("--host", default="db", help="PostgreSQL host (default: db)")
    parser.add_argument("--port", default="5432", help="PostgreSQL port")
    parser.add_argument("--user", default="odoo", help="PostgreSQL user")
    parser.add_argument("--password", default="odoo", help="PostgreSQL password")

    args = parser.parse_args()

    databases = DEFAULT_DATABASES if args.db == "all" else [args.db]

    for db_name in databases:
        try:
            conn = psycopg2.connect(
                dbname=db_name,
                user=args.user,
                password=args.password,
                host=args.host,
                port=args.port
            )
            fix_database(conn, db_name, args.ids)
            conn.close()
        except Exception as e:
            print(f"❌ خطأ أثناء الاتصال بقاعدة {db_name}: {e}")

if __name__ == "__main__":
    main()
