
import os
import html
from contextlib import asynccontextmanager
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Mount, Route

from database import get_db, init_db

from models import (
    search_jobs_db,
    add_application_db,
    list_applications_db,
    update_application_db,
)


# ==========================================
# INITIALIZE MCP SERVER
# ==========================================

mcp = MCPServer(
    "placemate-jobs",
    instructions=(
        "PlaceMate is a campus placement assistant. "
        "It helps students search placement jobs, "
        "apply for jobs, track applications, "
        "update application status, and prepare for interviews."
    ),
)


# ==========================================
# MCP TOOL 1: SEARCH JOBS
# ==========================================

@mcp.tool()
def search_jobs(
    keyword: str = "",
    location: str = "",
) -> list[dict]:
    """Search available placement jobs."""

    return search_jobs_db(
        keyword.strip(),
        location.strip(),
    )


# ==========================================
# MCP TOOL 2: ADD APPLICATION
# ==========================================

@mcp.tool()
def add_application(
    student_name: str,
    job_id: int,
) -> dict:
    """Save a student's job application."""

    student_name = student_name.strip()

    if not student_name:
        raise ToolError("Please provide a valid student name.")

    if job_id <= 0:
        raise ToolError("Please provide a valid job ID.")

    application = add_application_db(student_name, job_id)

    if application is None:
        raise ToolError(f"No job exists with ID {job_id}.")

    return application


# ==========================================
# MCP TOOL 3: LIST APPLICATIONS
# ==========================================

@mcp.tool()
def list_applications(student_name: str) -> list[dict]:
    """View a student's application history."""

    student_name = student_name.strip()

    if not student_name:
        raise ToolError("Please provide a student name.")

    return list_applications_db(student_name)


# ==========================================
# MCP TOOL 4: UPDATE STATUS
# ==========================================

@mcp.tool()
def update_status(
    application_id: int,
    status: Literal[
        "applied",
        "shortlisted",
        "interview",
        "offer",
        "rejected",
    ],
) -> dict:
    """Update a job application's status."""

    if application_id <= 0:
        raise ToolError("Please provide a valid application ID.")

    result = update_application_db(application_id, status)

    if result is None:
        raise ToolError(
            f"No application exists with ID {application_id}."
        )

    return result


# ==========================================
# MCP RESOURCE: JOB DETAILS
# ==========================================

@mcp.resource("jobs://{job_id}")
def job_details(job_id: int) -> str:
    """Read details of a particular job."""

    with get_db() as conn:
        job = conn.execute(
            "SELECT * FROM jobs WHERE id = ?",
            (job_id,),
        ).fetchone()

    if job is None:
        raise ValueError(f"No job found with ID {job_id}.")

    return (
        f"Job Title: {job['title']}\n"
        f"Company: {job['company']}\n"
        f"Location: {job['location']}\n"
        f"Required Skills: {job['skills']}"
    )


# ==========================================
# MCP PROMPT: INTERVIEW PREPARATION
# ==========================================

@mcp.prompt()
def interview_prep(job_title: str, company: str) -> str:
    """Generate an interview preparation prompt."""

    return (
        f"I have an interview for {job_title} at {company}. "
        "Act as an experienced interviewer. Ask me five "
        "technical questions, one at a time. After each answer, "
        "provide feedback and explain how I can improve."
    )


# ==========================================
# SHARED WEBSITE DESIGN
# ==========================================

def website_page(title: str, content: str) -> HTMLResponse:
    safe_title = html.escape(title)

    page = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>{safe_title} | PlaceMate</title>

        <style>
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }}

            body {{
                font-family: Arial, sans-serif;
                background: #f1f5f9;
                color: #172033;
                line-height: 1.6;
            }}

            nav {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 20px 8%;
                background: white;
                box-shadow: 0 2px 12px #0000000d;
            }}

            .logo {{
                font-size: 25px;
                font-weight: bold;
                color: #2563eb;
                text-decoration: none;
            }}

            nav a {{
                color: #334155;
                text-decoration: none;
                margin-left: 20px;
                font-weight: 600;
            }}

            .container {{
                max-width: 1100px;
                margin: 45px auto;
                padding: 0 20px;
            }}

            .hero {{
                background: linear-gradient(120deg, #101827, #1e40af);
                color: white;
                padding: 65px 8%;
            }}

            .hero h1 {{
                font-size: clamp(32px, 5vw, 48px);
                margin-bottom: 15px;
            }}

            .hero p {{
                color: #dbeafe;
                max-width: 650px;
            }}

            .button {{
                display: inline-block;
                background: #2563eb;
                color: white;
                border: none;
                padding: 12px 20px;
                border-radius: 8px;
                text-decoration: none;
                cursor: pointer;
                font-weight: bold;
                margin-top: 12px;
            }}

            .button:hover {{
                background: #1d4ed8;
            }}

            .cards {{
                display: grid;
                grid-template-columns:
                    repeat(auto-fit, minmax(260px, 1fr));
                gap: 22px;
                margin-top: 25px;
            }}

            .card {{
                background: white;
                padding: 25px;
                border-radius: 13px;
                box-shadow: 0 4px 15px #00000008;
            }}

            .card h3 {{
                color: #1d4ed8;
                margin-bottom: 8px;
            }}

            .card p {{
                color: #64748b;
                margin: 7px 0;
                overflow-wrap: anywhere;
            }}

            input {{
                width: 100%;
                padding: 12px;
                margin-top: 10px;
                border: 1px solid #cbd5e1;
                border-radius: 7px;
                font-size: 15px;
            }}

            .search {{
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
                margin: 20px 0;
            }}

            .search input {{
                flex: 1;
                min-width: 180px;
            }}

            .message {{
                margin-top: 12px;
                font-weight: bold;
                color: #15803d;
            }}

            footer {{
                background: #101827;
                color: #cbd5e1;
                padding: 25px;
                text-align: center;
                margin-top: 60px;
            }}

            @media(max-width: 600px) {{
                nav {{
                    padding: 18px 5%;
                    flex-wrap: wrap;
                    gap: 12px;
                }}

                nav a {{
                    margin-left: 10px;
                    font-size: 13px;
                }}

                .hero {{
                    padding: 55px 6%;
                }}
            }}
        </style>
    </head>

    <body>

        <nav>
            <a class="logo" href="/">PlaceMate</a>

            <div>
                <a href="/">Home</a>
                <a href="/jobs">Browse Jobs</a>
                <a href="/applications">Applications</a>
            </div>
        </nav>

        {content}

        <footer>
            © 2026 PlaceMate | Your Campus Placement Companion
        </footer>

    </body>
    </html>
    """

    return HTMLResponse(page)


# ==========================================
# HOMEPAGE
# ==========================================

async def homepage(request: Request):

    content = """
    <section class="hero">
        <h1>Find Your Future Career with PlaceMate.</h1>

        <p>
            Discover placement opportunities, apply for jobs,
            track your applications and prepare for interviews.
            Start your career journey today.
        </p>

        <a href="/jobs" class="button">
            Explore Available Jobs →
        </a>
    </section>

    <main class="container">
        <h2>Everything You Need for Placements</h2>

        <div class="cards">

            <div class="card">
                <h3>Browse Jobs</h3>
                <p>
                    Explore available placement opportunities
                    from your job database.
                </p>
                <a href="/jobs" class="button">View Jobs</a>
            </div>

            <div class="card">
                <h3>Apply for Jobs</h3>
                <p>
                    Submit applications for jobs that match
                    your interests and skills.
                </p>
            </div>

            <div class="card">
                <h3>Track Applications</h3>
                <p>
                    View your application history and
                    check your current application status.
                </p>
                <a href="/applications" class="button">
                    My Applications
                </a>
            </div>

            <div class="card">
                <h3>Interview Preparation</h3>
                <p>
                    Use the PlaceMate MCP interview preparation
                    prompt to practise for interviews.
                </p>
            </div>

        </div>
    </main>
    """

    return website_page("Campus Placement Portal", content)


# ==========================================
# BROWSE JOBS PAGE
# ==========================================

async def jobs_page(request: Request):

    keyword = request.query_params.get("keyword", "").strip()
    location = request.query_params.get("location", "").strip()

    jobs = search_jobs_db(keyword, location)

    job_cards = ""

    for job in jobs:
        job_id = int(job["id"])

        title = html.escape(str(job["title"]))
        company = html.escape(str(job["company"]))
        location_text = html.escape(str(job["location"]))
        skills = html.escape(str(job["skills"]))

        job_cards += f"""
        <div class="card">
            <h3>{title}</h3>

            <p><strong>Company:</strong> {company}</p>
            <p><strong>Location:</strong> {location_text}</p>
            <p><strong>Skills:</strong> {skills}</p>

            <input
                id="student-{job_id}"
                type="text"
                placeholder="Enter your full name"
                maxlength="100"
            >

            <button
                class="button"
                onclick="applyForJob({job_id})"
            >
                Apply Now
            </button>

            <div id="message-{job_id}" class="message"></div>
        </div>
        """

    if not job_cards:
        job_cards = """
        <div class="card">
            <h3>No jobs found</h3>
            <p>Try another keyword or location.</p>
        </div>
        """

    safe_keyword = html.escape(keyword, quote=True)
    safe_location = html.escape(location, quote=True)

    content = f"""
    <main class="container">

        <h1>Explore Placement Opportunities</h1>

        <p>Find jobs that match your skills and interests.</p>

        <form action="/jobs" method="get" class="search">

            <input
                type="text"
                name="keyword"
                placeholder="Search job title or skill"
                value="{safe_keyword}"
            >

            <input
                type="text"
                name="location"
                placeholder="Search location"
                value="{safe_location}"
            >

            <button class="button" type="submit">
                Search Jobs
            </button>

        </form>

        <div class="cards">
            {job_cards}
        </div>

    </main>

    <script>
        async function applyForJob(jobId) {{

            const nameInput =
                document.getElementById("student-" + jobId);

            const message =
                document.getElementById("message-" + jobId);

            const studentName = nameInput.value.trim();

            if (!studentName) {{
                message.style.color = "#dc2626";
                message.textContent =
                    "Please enter your name first.";
                return;
            }}

            message.style.color = "#64748b";
            message.textContent = "Submitting application...";

            try {{

                const response = await fetch("/apply", {{
                    method: "POST",
                    headers: {{
                        "Content-Type": "application/json"
                    }},
                    body: JSON.stringify({{
                        student_name: studentName,
                        job_id: jobId
                    }})
                }});

                const result = await response.json();

                if (!response.ok) {{
                    throw new Error(
                        result.error || "Application failed."
                    );
                }}

                message.style.color = "#15803d";
                message.textContent =
                    "Application submitted successfully!";

                nameInput.value = "";

            }} catch (error) {{

                message.style.color = "#dc2626";
                message.textContent = error.message;

            }}
        }}
    </script>
    """

    return website_page("Browse Jobs", content)


# ==========================================
# APPLY FOR JOB - WEBSITE API
# ==========================================

async def apply_job(request: Request):

    try:
        data = await request.json()

        student_name = str(
            data.get("student_name", "")
        ).strip()

        job_id = int(data.get("job_id", 0))

        if not student_name:
            return JSONResponse(
                {"error": "Please enter your name."},
                status_code=400,
            )

        if len(student_name) > 100:
            return JSONResponse(
                {"error": "Name is too long."},
                status_code=400,
            )

        if job_id <= 0:
            return JSONResponse(
                {"error": "Invalid job ID."},
                status_code=400,
            )

        application = add_application_db(
            student_name,
            job_id,
        )

        if application is None:
            return JSONResponse(
                {"error": "This job does not exist."},
                status_code=404,
            )

        return JSONResponse({
            "success": True,
            "message": "Application submitted successfully.",
            "application": application,
        })

    except (ValueError, TypeError):
        return JSONResponse(
            {"error": "Invalid application details."},
            status_code=400,
        )

    except Exception:
        return JSONResponse(
            {"error": "Unable to submit application. Please try again."},
            status_code=500,
        )


# ==========================================
# APPLICATION HISTORY PAGE
# ==========================================

async def applications_page(request: Request):

    student_name = request.query_params.get(
        "student_name", ""
    ).strip()

    applications_html = ""

    if student_name:

        applications = list_applications_db(student_name)

        if applications:

            for application in applications:

                title = html.escape(
                    str(application["job_title"])
                )

                company = html.escape(
                    str(application["company"])
                )

                status = html.escape(
                    str(application["status"])
                )

                applications_html += f"""
                <div class="card">
                    <h3>{title}</h3>

                    <p><strong>Company:</strong> {company}</p>

                    <p>
                        <strong>Application ID:</strong>
                        {application['id']}
                    </p>

                    <p>
                        <strong>Status:</strong>
                        {status.title()}
                    </p>

                    <p>
                        <strong>Applied on:</strong>
                        {html.escape(str(application['created_at']))}
                    </p>
                </div>
                """

        else:

            applications_html = """
            <div class="card">
                <h3>No applications found</h3>
                <p>No applications were found for this name.</p>
            </div>
            """

    content = f"""
    <main class="container">

        <h1>My Applications</h1>

        <p>Enter your name to view your application history.</p>

        <form action="/applications" method="get" class="search">

            <input
                type="text"
                name="student_name"
                placeholder="Enter your student name"
                value="{html.escape(student_name, quote=True)}"
                required
            >

            <button class="button" type="submit">
                View Applications
            </button>

        </form>

        <div class="cards">
            {applications_html}
        </div>

    </main>
    """

    return website_page("My Applications", content)


# ==========================================
# MCP HTTP APPLICATION
# ==========================================

mcp_http_app = mcp.streamable_http_app(
    host="0.0.0.0",
    stateless_http=True,
    json_response=True,
)


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: Starlette):

    init_db()

    async with mcp.session_manager.run():
        yield


# ==========================================
# MAIN STARLETTE APPLICATION
# ==========================================

app = Starlette(
    routes=[
        Route("/", homepage),
        Route("/jobs", jobs_page),
        Route("/apply", apply_job, methods=["POST"]),
        Route("/applications", applications_page),
        Mount("/", app=mcp_http_app),
    ],
    lifespan=lifespan,
)


# ==========================================
# LOCAL AND RENDER EXECUTION
# ==========================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
    )
