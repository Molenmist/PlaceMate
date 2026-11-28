
import os
from contextlib import asynccontextmanager
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from starlette.applications import Starlette
from starlette.responses import HTMLResponse
from starlette.routing import Mount, Route

from database import get_db, init_db

from models import (
    search_jobs_db,
    add_application_db,
    list_applications_db,
    update_application_db
)


# Initialize MCP Server
mcp = MCPServer(
    "placemate-jobs",
    instructions=(
        "PlaceMate is a campus placement assistant. "
        "It helps students search jobs and track applications."
    )
)


# TOOL 1: SEARCH JOBS
@mcp.tool()
def search_jobs(keyword: str = "", location: str = "") -> list[dict]:
    """Search jobs by keyword and location."""
    return search_jobs_db(keyword, location)


# TOOL 2: ADD APPLICATION
@mcp.tool()
def add_application(student_name: str, job_id: int) -> dict:
    """Save a student's job application."""

    if not student_name.strip():
        raise ToolError("Student name cannot be empty.")

    application = add_application_db(student_name, job_id)

    if application is None:
        raise ToolError(f"Job ID {job_id} does not exist.")

    return application


# TOOL 3: LIST APPLICATIONS
@mcp.tool()
def list_applications(student_name: str) -> list[dict]:
    """Display a student's application history."""

    if not student_name.strip():
        raise ToolError("Student name cannot be empty.")

    return list_applications_db(student_name)


# TOOL 4: UPDATE STATUS
@mcp.tool()
def update_status(
    application_id: int,
    status: Literal[
        "applied",
        "shortlisted",
        "interview",
        "offer",
        "rejected"
    ]
) -> dict:
    """Update the status of a job application."""

    result = update_application_db(application_id, status)

    if result is None:
        raise ToolError(
            f"Application ID {application_id} does not exist."
        )

    return result


# RESOURCE: JOB DETAILS
@mcp.resource("jobs://{job_id}")
def job_details(job_id: int) -> str:
    """Read details of a particular job."""

    with get_db() as conn:
        job = conn.execute(
            "SELECT * FROM jobs WHERE id = ?",
            (job_id,)
        ).fetchone()

    if job is None:
        raise ValueError(f"No job found with ID {job_id}.")

    return (
        f"Job Title: {job['title']}\n"
        f"Company: {job['company']}\n"
        f"Location: {job['location']}\n"
        f"Required Skills: {job['skills']}"
    )


# PROMPT: INTERVIEW PREPARATION
@mcp.prompt()
def interview_prep(job_title: str, company: str) -> str:
    """Generate an interview preparation prompt."""

    return (
        f"I have an interview for {job_title} at {company}. "
        "Act as an experienced interviewer. Ask me five "
        "technical questions, one at a time. After each answer, "
        "provide feedback and explain how I can improve."
    )


# HOMEPAGE
async def homepage(request):
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>PlaceMate</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {
                margin: 0;
                min-height: 100vh;
                display: flex;
                justify-content: center;
                align-items: center;
                background: #101827;
                color: white;
                font-family: Arial, sans-serif;
                text-align: center;
            }
            .container {
                padding: 35px;
                max-width: 550px;
            }
            h1 {
                font-size: 42px;
                color: #60a5fa;
            }
            p {
                color: #cbd5e1;
                line-height: 1.7;
            }
            .status {
                display: inline-block;
                padding: 10px 18px;
                background: #14532d;
                color: #86efac;
                border-radius: 20px;
                margin: 15px;
            }
            a {
                color: #60a5fa;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>PlaceMate</h1>
            <div class="status">● Server Running</div>
            <p>Your campus placement assistant is online.</p>
            <p>MCP endpoint: <code>/mcp</code></p>
            <p>Connect using MCP Inspector or a compatible AI client.</p>
        </div>
    </body>
    </html>
    """)


# MCP HTTP APPLICATION
mcp_http_app = mcp.streamable_http_app(host="0.0.0.0")


# STARTUP LIFESPAN
@asynccontextmanager
async def lifespan(app):
    init_db()

    async with mcp.session_manager.run():
        yield


# COMBINED APPLICATION
app = Starlette(
    routes=[
        Route("/", homepage),
        Mount("/", app=mcp_http_app),
    ],
    lifespan=lifespan,
)


# LOCAL EXECUTION
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000"))
    )
