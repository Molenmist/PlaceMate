from database import get_db


def search_jobs_db(keyword="", location=""):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM jobs
            WHERE (title LIKE ? OR skills LIKE ? OR company LIKE ?)
              AND location LIKE ?
            ORDER BY id DESC
            """,
            (
                f"%{keyword}%",
                f"%{keyword}%",
                f"%{keyword}%",
                f"%{location}%",
            ),
        ).fetchall()
        return [dict(row) for row in rows]


def add_application_db(student_name, job_id, email):
    with get_db() as conn:
        job = conn.execute(
            "SELECT * FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()
        if job is None:
            return None

        cursor = conn.execute(
            """
            INSERT INTO applications (student_name, job_id, email)
            VALUES (?, ?, ?)
            """,
            (student_name.strip(), job_id, email.strip().lower()),
        )
        row = conn.execute(
            """
            SELECT a.*, j.title AS job_title, j.company
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            WHERE a.id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def get_application_by_id_and_email_db(application_id, email):
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT a.id, a.student_name, a.email, a.job_id, a.status,
                   a.created_at, j.title AS job_title, j.company, j.location
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            WHERE a.id = ? AND lower(a.email) = lower(?)
            """,
            (application_id, email.strip()),
        ).fetchone()
        return dict(row) if row else None


def list_all_applications_db():
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT a.id, a.student_name, a.email, a.job_id, a.status,
                   a.created_at, j.title AS job_title, j.company
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            ORDER BY a.id DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def update_application_db(application_id, status):
    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE applications SET status = ? WHERE id = ?",
            (status, application_id),
        )
        if cursor.rowcount == 0:
            return None
        row = conn.execute(
            """
            SELECT a.*, j.title AS job_title, j.company
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            WHERE a.id = ?
            """,
            (application_id,),
        ).fetchone()
        return dict(row) if row else None


# Kept for compatibility with any existing local scripts.
def list_applications_db(student_name):
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT a.id, a.student_name, a.job_id, a.status, a.created_at,
                   j.title AS job_title, j.company
            FROM applications a
            JOIN jobs j ON a.job_id = j.id
            WHERE a.student_name = ? COLLATE NOCASE
            ORDER BY a.id DESC
            """,
            (student_name,),
        ).fetchall()
        return [dict(row) for row in rows]
