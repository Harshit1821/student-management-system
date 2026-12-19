import os
from contextlib import contextmanager

import psycopg2
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing from .env")


# Initialize FastAPI
app = FastAPI(
    title="Student Management API",
    version="1.0.0"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Create a fresh database connection for each request
@contextmanager
def get_db_connection():
    conn = psycopg2.connect(DATABASE_URL)

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# Pydantic models
class StudentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    course: str = Field(min_length=1, max_length=100)


class StudentUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    course: str = Field(min_length=1, max_length=100)


class StudentPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    course: str | None = Field(default=None, min_length=1, max_length=100)


# 1. Get all students
@app.get("/students")
def get_all_students():

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute(
                    "SELECT id, name, course FROM students ORDER BY id"
                )

                rows = cursor.fetchall()

        return [
            {
                "id": row[0],
                "name": row[1],
                "course": row[2]
            }
            for row in rows
        ]

    except psycopg2.Error:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve students from database"
        )


# 2. Get a single student
@app.get("/students/{student_id}")
def get_single_student(student_id: int):

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute(
                    "SELECT id, name, course FROM students WHERE id = %s",
                    (student_id,)
                )

                row = cursor.fetchone()

                if row is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Student not found"
                    )

        return {
            "id": row[0],
            "name": row[1],
            "course": row[2]
        }

    except psycopg2.Error:
        raise HTTPException(
            status_code=503,
            detail="Database operation failed"
        )


# 3. Create a student
@app.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(student: StudentCreate):

    try:
        name = student.name.strip()
        course = student.course.strip()

        if not name or not course:
            raise HTTPException(
                status_code=422,
                detail="Name and course cannot be empty"
            )

        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO students (name, course)
                    VALUES (%s, %s)
                    RETURNING id, name, course
                    """,
                    (name, course)
                )

                row = cursor.fetchone()

        return {
            "message": "Student added successfully",
            "student": {
                "id": row[0],
                "name": row[1],
                "course": row[2]
            }
        }

    except HTTPException:
        raise

    except psycopg2.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Duplicate student record"
        )

    except psycopg2.Error as e:
        print("DATABASE ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail="Database insertion failed"
        )

# 4. Update complete student record (PUT)
@app.put("/students/{student_id}")
def update_student_record(
    student_id: int,
    student: StudentUpdate
):

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    UPDATE students
                    SET name = %s, course = %s
                    WHERE id = %s
                    RETURNING id, name, course
                    """,
                    (student.name, student.course, student_id)
                )

                row = cursor.fetchone()

                if row is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Student not found"
                    )

        return {
            "id": row[0],
            "name": row[1],
            "course": row[2]
        }

    except psycopg2.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Student update conflicts with existing data"
        )

    except psycopg2.Error:
        raise HTTPException(
            status_code=500,
            detail="Failed to update student"
        )


# 5. Partially update student record (PATCH)
@app.patch("/students/{student_id}")
def update_student_partial(
    student_id: int,
    student: StudentPatch
):

    updates = student.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    if not updates:
        raise HTTPException(
            status_code=422,
            detail="Provide at least one field to update"
        )

    # Only these predefined fields are allowed
    allowed_fields = {"name", "course"}

    if not set(updates).issubset(allowed_fields):
        raise HTTPException(
            status_code=400,
            detail="Invalid update field"
        )

    set_clause = ", ".join(
        f"{field} = %s" for field in updates
    )

    values = list(updates.values())

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                query = f"""
                    UPDATE students
                    SET {set_clause}
                    WHERE id = %s
                    RETURNING id, name, course
                """

                cursor.execute(
                    query,
                    (*values, student_id)
                )

                row = cursor.fetchone()

                if row is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Student not found"
                    )

        return {
            "id": row[0],
            "name": row[1],
            "course": row[2]
        }

    except psycopg2.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Student update conflicts with existing data"
        )

    except psycopg2.Error:
        raise HTTPException(
            status_code=500,
            detail="Failed to update student"
        )


# 6. Delete student
@app.delete("/students/{student_id}")
def delete_student_record(student_id: int):

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    DELETE FROM students
                    WHERE id = %s
                    RETURNING id
                    """,
                    (student_id,)
                )

                deleted = cursor.fetchone()

                if deleted is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Student not found"
                    )

        return {
            "message": "Student deleted successfully",
            "id": deleted[0]
        }

    except psycopg2.Error:
        raise HTTPException(
            status_code=500,
            detail="Failed to delete student"
        )