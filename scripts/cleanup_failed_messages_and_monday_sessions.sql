-- ============================================================================
-- SQL Cleanup Script:
-- 1. Delete all failed, draft, or retry WhatsApp messages and attachments
-- 2. Delete all failed/exception mail queue entries (that retry via mail cron)
-- 3. Delete all group schedules on Monday (weekday '0' = Monday / الإثنين)
-- 4. Delete all sessions and attendances scheduled on Monday
-- ============================================================================

BEGIN;

-- 1. WhatsApp: Remove attachment relations for failed / draft / error messages
DELETE FROM school_wa_msg_attach_rel
WHERE msg_id IN (
    SELECT id FROM school_whatsapp_message
    WHERE state IN ('failed', 'draft', 'sending')
       OR delivery_status = 'failed'
       OR (error_message IS NOT NULL AND error_message != '')
);

-- 1b. WhatsApp: Delete all failed, draft, or error messages so they never retry
DELETE FROM school_whatsapp_message
WHERE state IN ('failed', 'draft', 'sending')
   OR delivery_status = 'failed'
   OR (error_message IS NOT NULL AND error_message != '');

-- 2. Mail Queue: Delete failed email queue records that keep retrying in background
DELETE FROM mail_mail
WHERE state IN ('exception', 'cancel');

-- 3. Group Schedules: Delete Monday recurring schedules (weekday '0' = Monday / الإثنين)
DELETE FROM school_course_schedule
WHERE weekday = '0';

-- 3b. Group Fallback: Reset weekday field on course groups if set to Monday ('0')
UPDATE school_course_group
SET weekday = NULL, time_start = 0.0, time_end = 0.0
WHERE weekday = '0';

-- 4. Sessions: Delete student attendances linked to Monday sessions (ISODOW 1 = Monday)
DELETE FROM school_attendance
WHERE session_id IN (
    SELECT id FROM school_course_session
    WHERE EXTRACT(ISODOW FROM COALESCE(date, start_datetime::date)) = 1
);

-- 4b. Sessions: Delete quiz relations linked to Monday sessions
DELETE FROM school_course_session_school_quiz_rel
WHERE school_course_session_id IN (
    SELECT id FROM school_course_session
    WHERE EXTRACT(ISODOW FROM COALESCE(date, start_datetime::date)) = 1
);

-- 4c. Sessions: Delete the Monday sessions themselves
DELETE FROM school_course_session
WHERE EXTRACT(ISODOW FROM COALESCE(date, start_datetime::date)) = 1;

COMMIT;
