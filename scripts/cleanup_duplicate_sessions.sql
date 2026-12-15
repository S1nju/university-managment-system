-- ============================================================================
-- SQL Script: Cleanup Duplicate Sessions in School Management (school_pedagogy)
-- ============================================================================
-- Purpose:
--   Safely detects and removes duplicate sessions for the same group on the same date/time.
--   Preserves attendance history by:
--     1. Prioritizing sessions with taken attendance (state != 'pending').
--     2. Prioritizing sessions with more attendance records.
--     3. Prioritizing older records (earliest ID).
--     4. Moving any non-duplicate student attendances from duplicate sessions
--        to the keeper session before deletion.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- STEP 1: PREVIEW DUPLICATE SESSIONS (Run this first to inspect what will be deleted)
-- ----------------------------------------------------------------------------
WITH ranked_sessions AS (
    SELECT 
        s.id AS duplicate_id,
        s.name AS session_name,
        s.group_id,
        g.name AS group_name,
        s.date AS session_date,
        s.start_datetime,
        COUNT(a.id) AS total_attendances,
        COUNT(CASE WHEN a.state != 'pending' THEN 1 END) AS taken_attendances,
        ROW_NUMBER() OVER (
            PARTITION BY s.group_id, COALESCE(s.date, s.start_datetime::date)
            ORDER BY 
                COUNT(CASE WHEN a.state != 'pending' THEN 1 END) DESC,
                COUNT(a.id) DESC,
                s.id ASC
        ) AS rank_num,
        FIRST_VALUE(s.id) OVER (
            PARTITION BY s.group_id, COALESCE(s.date, s.start_datetime::date)
            ORDER BY 
                COUNT(CASE WHEN a.state != 'pending' THEN 1 END) DESC,
                COUNT(a.id) DESC,
                s.id ASC
        ) AS keeper_id
    FROM school_course_session s
    JOIN school_course_group g ON g.id = s.group_id
    LEFT JOIN school_attendance a ON a.session_id = s.id
    WHERE s.group_id IS NOT NULL
    GROUP BY s.id, s.name, s.group_id, g.name, s.date, s.start_datetime
)
SELECT 
    duplicate_id,
    session_name,
    group_id,
    group_name,
    session_date,
    start_datetime,
    total_attendances,
    taken_attendances,
    keeper_id
FROM ranked_sessions
WHERE rank_num > 1
ORDER BY group_id, session_date, duplicate_id;


-- ----------------------------------------------------------------------------
-- STEP 2: TRANSACTIONAL SAFE CLEANUP
-- ----------------------------------------------------------------------------
BEGIN;

-- 2.1. Create a temporary mapping of duplicate_id -> keeper_id
CREATE TEMP TABLE tmp_duplicate_sessions ON COMMIT DROP AS
WITH ranked_sessions AS (
    SELECT 
        s.id AS duplicate_id,
        ROW_NUMBER() OVER (
            PARTITION BY s.group_id, COALESCE(s.date, s.start_datetime::date)
            ORDER BY 
                COUNT(CASE WHEN a.state != 'pending' THEN 1 END) DESC,
                COUNT(a.id) DESC,
                s.id ASC
        ) AS rank_num,
        FIRST_VALUE(s.id) OVER (
            PARTITION BY s.group_id, COALESCE(s.date, s.start_datetime::date)
            ORDER BY 
                COUNT(CASE WHEN a.state != 'pending' THEN 1 END) DESC,
                COUNT(a.id) DESC,
                s.id ASC
        ) AS keeper_id
    FROM school_course_session s
    LEFT JOIN school_attendance a ON a.session_id = s.id
    WHERE s.group_id IS NOT NULL
    GROUP BY s.id, s.group_id, s.date, s.start_datetime
)
SELECT duplicate_id, keeper_id
FROM ranked_sessions
WHERE rank_num > 1;

-- 2.2. If a duplicate session has attendance for a student that does NOT exist
--      in the keeper session, move it to the keeper session
UPDATE school_attendance att
SET session_id = map.keeper_id
FROM tmp_duplicate_sessions map
WHERE att.session_id = map.duplicate_id
  AND NOT EXISTS (
      SELECT 1 
      FROM school_attendance existing
      WHERE existing.session_id = map.keeper_id
        AND existing.student_id = att.student_id
  );

-- 2.3. Remove remaining attendances on duplicate sessions (already present on keeper)
DELETE FROM school_attendance
WHERE session_id IN (SELECT duplicate_id FROM tmp_duplicate_sessions);

-- 2.4. Remove quiz relations linked to duplicate sessions
DELETE FROM school_course_session_school_quiz_rel
WHERE school_course_session_id IN (SELECT duplicate_id FROM tmp_duplicate_sessions);

-- 2.5. Delete the duplicate sessions
DELETE FROM school_course_session
WHERE id IN (SELECT duplicate_id FROM tmp_duplicate_sessions);

-- Commit transaction
COMMIT;


-- ----------------------------------------------------------------------------
-- STEP 3: VERIFICATION
-- ----------------------------------------------------------------------------
-- Confirm that no duplicates remain:
SELECT 
    group_id, 
    COALESCE(date, start_datetime::date) as session_date, 
    COUNT(*) as session_count
FROM school_course_session
WHERE group_id IS NOT NULL
GROUP BY group_id, COALESCE(date, start_datetime::date)
HAVING COUNT(*) > 1;
