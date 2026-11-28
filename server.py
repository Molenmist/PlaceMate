import os
import html
import secrets
from contextlib import asynccontextmanager
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse
from starlette.routing import Mount, Route

from database import get_db, init_db, verify_admin_credentials
from models import (
    search_jobs_db,
    add_application_db,
    get_application_by_id_and_email_db,
    list_all_applications_db,
    update_application_db,
)

STATUSES = ("applied", "shortlisted", "interview", "offer", "rejected")

mcp = MCPServer(
    "placemate-jobs",
    instructions=(
        "PlaceMate helps students search jobs, apply, securely track applications "
        "using application ID and email, and prepare for interviews. Admin status "
        "updates require valid admin credentials."
    ),
)


@mcp.tool()
def search_jobs(keyword: str = "", location: str = "") -> list[dict]:
    """Search available placement jobs."""
    return search_jobs_db(keyword.strip(), location.strip())


@mcp.tool()
def add_application(student_name: str, email: str, job_id: int) -> dict:
    """Submit a student's job application. An email is required for tracking."""
    student_name = student_name.strip()
    email = email.strip()
    if not student_name or len(student_name) > 100:
        raise ToolError("Please provide a valid student name (maximum 100 characters).")
    if "@" not in email or len(email) > 254:
        raise ToolError("Please provide a valid email address.")
    if job_id <= 0:
        raise ToolError("Please provide a valid job ID.")
    application = add_application_db(student_name, job_id, email)
    if application is None:
        raise ToolError(f"No job exists with ID {job_id}.")
    return application


@mcp.tool()
def list_applications(application_id: int, email: str) -> dict:
    """Track one application using its ID and the email used to apply."""
    if application_id <= 0 or not email.strip():
        raise ToolError("Please provide a valid application ID and email.")
    application = get_application_by_id_and_email_db(application_id, email)
    if application is None:
        raise ToolError("No application matches that ID and email.")
    return application


@mcp.tool()
def update_status(
    admin_user_id: str,
    admin_password: str,
    application_id: int,
    status: Literal["applied", "shortlisted", "interview", "offer", "rejected"],
) -> dict:
    """Admin-only status update. Requires the administrator's login credentials."""
    if not verify_admin_credentials(admin_user_id, admin_password):
        raise ToolError("Admin authentication failed.")
    if application_id <= 0:
        raise ToolError("Please provide a valid application ID.")
    result = update_application_db(application_id, status)
    if result is None:
        raise ToolError(f"No application exists with ID {application_id}.")
    return result


@mcp.resource("jobs://{job_id}")
def job_details(job_id: int) -> str:
    """Read details of a particular job."""
    with get_db() as conn:
        job = conn.execute(
            "SELECT * FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()
    if job is None:
        raise ValueError(f"No job found with ID {job_id}.")
    return (
        f"Job Title: {job['title']}\n"
        f"Company: {job['company']}\n"
        f"Location: {job['location']}\n"
        f"Required Skills: {job['skills']}"
    )


@mcp.prompt()
def interview_prep(job_title: str, company: str) -> str:
    """Create an interactive interview preparation prompt."""
    return (
        f"I am preparing for an interview for {job_title} at {company}. "
        "Act as an experienced interviewer and career coach. First ask me "
        "about my experience level. Then conduct a mock interview with five "
        "role-specific technical questions and three HR questions, one at a "
        "time. Wait for each answer, give constructive feedback, show a stronger "
        "sample answer, and finish with a preparation checklist."
    )


def website_page(title: str, content: str) -> HTMLResponse:
    safe_title = html.escape(title)
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe_title} | PlaceMate</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:Arial,sans-serif;background:#f1f5f9;color:#172033;line-height:1.6}}
nav{{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;padding:18px 7%;background:white;box-shadow:0 2px 12px #0000000d}}
.logo{{font-size:25px;font-weight:bold;color:#2563eb;text-decoration:none}}
nav a{{color:#334155;text-decoration:none;margin-left:14px;font-weight:600}}
.container{{max-width:1100px;margin:38px auto;padding:0 20px}}
.hero{{background:linear-gradient(120deg,#101827,#1e40af);color:white;padding:60px 8%}}
.hero h1{{font-size:clamp(30px,5vw,46px);margin-bottom:12px}}
.hero p{{color:#dbeafe;max-width:700px}}
.button{{display:inline-block;background:#2563eb;color:white;border:0;padding:11px 18px;border-radius:8px;text-decoration:none;cursor:pointer;font-weight:bold;margin-top:12px}}
.button:hover{{background:#1d4ed8}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px;margin-top:22px}}
.card{{background:white;padding:22px;border-radius:12px;box-shadow:0 4px 15px #00000008;overflow-wrap:anywhere}}
.card h3{{color:#1d4ed8;margin-bottom:8px}}
.card p{{color:#64748b;margin:7px 0}}
input,select{{width:100%;padding:11px;margin-top:9px;border:1px solid #cbd5e1;border-radius:7px;font-size:15px;background:white}}
label{{display:block;font-weight:600;margin-top:12px}}
.search{{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}}
.search input{{flex:1;min-width:180px}}
.message{{margin-top:12px;font-weight:bold}}
.status{{display:inline-block;padding:4px 9px;background:#e0e7ff;border-radius:20px;font-weight:bold}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f8fafc;border:1px solid #cbd5e1;padding:16px;border-radius:8px;margin-top:14px}}
footer{{background:#101827;color:#cbd5e1;padding:24px;text-align:center;margin-top:55px}}
@media(max-width:600px){{nav{{padding:16px 5%}}nav a{{font-size:13px;margin-left:7px}}.hero{{padding:45px 6%}}}}
</style>
</head>
<body>
<nav>
<a class="logo" href="/">PlaceMate</a>
<div>
<a href="/">Home</a><a href="/jobs">Jobs</a><a href="/applications">Track</a>
<a href="/interview-prep">Interview Prep</a><a href="/admin/login">Admin</a>
</div>
</nav>
{content}
<footer>© 2026 PlaceMate | Your Campus Placement Companion</footer>
</body></html>"""
    return HTMLResponse(page)


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token


def valid_csrf(request: Request, submitted: str) -> bool:
    expected = request.session.get("csrf_token", "")
    return bool(expected and submitted and secrets.compare_digest(expected, submitted))


def admin_logged_in(request: Request) -> bool:
    return request.session.get("admin_authenticated") is True


async def homepage(request: Request):
    content = """
<section class="hero">
<h1>Find Your Future Career with PlaceMate.</h1>
<p>Discover placement opportunities, apply without creating an account, track your application securely, and prepare for interviews.</p>
<a href="/jobs" class="button">Explore Available Jobs</a>
</section>
<main class="container">
<h2>Everything You Need for Placements</h2>
<div class="cards">
<div class="card"><h3>Browse and Apply</h3><p>Explore placement opportunities and apply using your name and email.</p><a class="button" href="/jobs">View Jobs</a></div>
<div class="card"><h3>Track Application</h3><p>Use your application ID and email address to check your status.</p><a class="button" href="/applications">Track Now</a></div>
<div class="card"><h3>Interview Preparation</h3><p>Generate a role-specific mock interview prompt and practise at your own pace.</p><a class="button" href="/interview-prep">Prepare Now</a></div>
<div class="card"><h3>Admin Portal</h3><p>Authorised staff can securely review applications and update statuses.</p><a class="button" href="/admin/login">Admin Login</a></div>
</div></main>"""
    return website_page("Campus Placement Portal", content)


async def jobs_page(request: Request):
    keyword = request.query_params.get("keyword", "").strip()
    location = request.query_params.get("location", "").strip()
    jobs = search_jobs_db(keyword, location)
    cards = ""
    for job in jobs:
        jid = int(job["id"])
        title = html.escape(str(job["title"]))
        company = html.escape(str(job["company"]))
        loc = html.escape(str(job["location"]))
        skills = html.escape(str(job["skills"]))
        cards += f"""
<div class="card">
<h3>{title}</h3><p><b>Company:</b> {company}</p>
<p><b>Location:</b> {loc}</p><p><b>Skills:</b> {skills}</p>
<label for="name-{jid}">Your full name</label><input id="name-{jid}" maxlength="100" autocomplete="name" required>
<label for="email-{jid}">Your email</label><input id="email-{jid}" type="email" maxlength="254" autocomplete="email" required>
<button class="button" onclick="applyForJob({jid})">Apply Now</button>
<div class="message" id="message-{jid}"></div>
</div>"""
    if not cards:
        cards = '<div class="card"><h3>No jobs found</h3><p>Try another keyword or location.</p></div>'
    content = f"""
<main class="container"><h1>Explore Placement Opportunities</h1>
<form action="/jobs" method="get" class="search">
<input name="keyword" placeholder="Search job title or skill" value="{html.escape(keyword, quote=True)}">
<input name="location" placeholder="Search location" value="{html.escape(location, quote=True)}">
<button class="button" type="submit">Search Jobs</button></form>
<div class="cards">{cards}</div></main>
<script>
async function applyForJob(jobId) {{
 const name=document.getElementById("name-"+jobId).value.trim();
 const email=document.getElementById("email-"+jobId).value.trim();
 const msg=document.getElementById("message-"+jobId);
 if(!name || !email || !email.includes("@")){{msg.style.color="#dc2626";msg.textContent="Enter your name and a valid email.";return;}}
 msg.textContent="Submitting application...";
 try {{
  const r=await fetch("/apply",{{method:"POST",headers:{{"Content-Type":"application/json"}},body:JSON.stringify({{student_name:name,email:email,job_id:jobId}})}});
  const data=await r.json(); if(!r.ok) throw new Error(data.error || "Application failed.");
  msg.style.color="#15803d";msg.textContent="Applied! Your application ID is "+data.application.id+". Save this ID to track your status.";
 }} catch(e) {{msg.style.color="#dc2626";msg.textContent=e.message;}}
}}
</script>"""
    return website_page("Browse Jobs", content)


async def apply_job(request: Request):
    try:
        data = await request.json()
        name = str(data.get("student_name", "")).strip()
        email = str(data.get("email", "")).strip()
        job_id = int(data.get("job_id", 0))
        if not name or len(name) > 100:
            return JSONResponse({"error": "Enter a valid name (maximum 100 characters)."}, status_code=400)
        if "@" not in email or len(email) > 254:
            return JSONResponse({"error": "Enter a valid email address."}, status_code=400)
        if job_id <= 0:
            return JSONResponse({"error": "Invalid job ID."}, status_code=400)
        application = add_application_db(name, job_id, email)
        if application is None:
            return JSONResponse({"error": "This job does not exist."}, status_code=404)
        return JSONResponse({
            "success": True,
            "message": "Application submitted.",
            "application": {"id": application["id"], "status": application["status"]},
        })
    except (ValueError, TypeError):
        return JSONResponse({"error": "Invalid application details."}, status_code=400)
    except Exception:
        return JSONResponse({"error": "Unable to submit application. Please try again."}, status_code=500)


async def applications_page(request: Request):
    application = None
    error = ""
    app_id = request.query_params.get("application_id", "").strip()
    email = request.query_params.get("email", "").strip()
    if app_id or email:
        try:
            if not app_id.isdigit() or not email:
                raise ValueError
            application = get_application_by_id_and_email_db(int(app_id), email)
            if application is None:
                error = "No application matches that application ID and email."
        except ValueError:
            error = "Enter a valid application ID and email."
    result_html = ""
    if application:
        result_html = f"""
<div class="card"><h3>{html.escape(str(application['job_title']))}</h3>
<p><b>Company:</b> {html.escape(str(application['company']))}</p>
<p><b>Student:</b> {html.escape(str(application['student_name']))}</p>
<p><b>Application ID:</b> {application['id']}</p>
<p><b>Status:</b> <span class="status">{html.escape(str(application['status']).title())}</span></p>
<p><b>Applied on:</b> {html.escape(str(application['created_at']))}</p></div>"""
    elif error:
        result_html = f'<div class="card"><p style="color:#b91c1c">{html.escape(error)}</p></div>'
    content = f"""
<main class="container"><h1>Track Your Application</h1>
<p>Enter the application ID shown after applying and the same email address you used.</p>
<form action="/applications" method="get" class="card">
<label>Application ID</label><input name="application_id" inputmode="numeric" required value="{html.escape(app_id, quote=True)}">
<label>Email address</label><input name="email" type="email" required value="{html.escape(email, quote=True)}">
<button class="button" type="submit">Check Status</button></form>
<div style="margin-top:20px">{result_html}</div></main>"""
    return website_page("Track Application", content)


async def interview_prep_page(request: Request):
    jobs = search_jobs_db()
    selected_id = request.query_params.get("job_id", "")
    selected = None
    for job in jobs:
        if str(job["id"]) == selected_id:
            selected = job
            break
    options = "".join(
        f'<option value="{int(j["id"])}" {"selected" if selected and int(selected["id"]) == int(j["id"]) else ""}>{html.escape(str(j["title"]))} — {html.escape(str(j["company"]))}</option>'
        for j in jobs
    )
    prompt_html = ""
    if selected:
        prompt = (
            f"I am preparing for an interview for {selected['title']} at {selected['company']}. "
            f"The role is based in {selected['location']} and requires these skills: {selected['skills']}. "
            "Act as an experienced interviewer and career coach. Ask me five role-specific technical "
            "questions and three HR questions, one at a time. Wait for each answer. After every answer, "
            "give constructive feedback, explain what was strong or missing, and provide an improved "
            "sample answer. Finish with a personalised study plan and preparation checklist."
        )
        prompt_html = f"""
<h2 style="margin-top:24px">Your Interview Preparation Prompt</h2>
<pre id="generated-prompt">{html.escape(prompt)}</pre>
<button class="button" type="button" onclick="navigator.clipboard.writeText(document.getElementById('generated-prompt').innerText).then(()=>document.getElementById('copy-message').textContent='Prompt copied!')">Copy Prompt</button>
<span id="copy-message" class="message"></span>
<p>Paste this prompt into an AI chat assistant to begin your mock interview.</p>"""
    content = f"""
<main class="container"><div class="card">
<h1>Interview Preparation</h1>
<p>Choose a placement role to generate a prompt for a mock interview. No student login is needed.</p>
<form action="/interview-prep" method="get">
<label>Select job role</label><select name="job_id" required><option value="">Choose a job</option>{options}</select>
<button class="button" type="submit">Generate Interview Prompt</button>
</form>{prompt_html}</div></main>"""
    return website_page("Interview Preparation", content)


async def admin_login(request: Request):
    error = ""
    if request.method == "POST":
        form = await request.form()
        if not valid_csrf(request, str(form.get("csrf_token", ""))):
            error = "Your session expired. Please try again."
        else:
            user_id = str(form.get("user_id", "")).strip()
            password = str(form.get("password", ""))
            if verify_admin_credentials(user_id, password):
                request.session.clear()
                request.session["admin_authenticated"] = True
                request.session["admin_user_id"] = user_id
                csrf_token(request)
                return RedirectResponse("/admin", status_code=303)
            error = "Invalid admin ID or password."
    token = csrf_token(request)
    content = f"""
<main class="container"><div class="card" style="max-width:480px;margin:auto">
<h1>Admin Login</h1><p>Only authorised placement administrators can sign in.</p>
{f'<p style="color:#b91c1c">{html.escape(error)}</p>' if error else ''}
<form method="post" action="/admin/login">
<input type="hidden" name="csrf_token" value="{html.escape(token, quote=True)}">
<label>Admin ID</label><input name="user_id" required autocomplete="username">
<label>Password</label><input type="password" name="password" required autocomplete="current-password">
<button class="button" type="submit">Login</button></form></div></main>"""
    return website_page("Admin Login", content)


async def admin_dashboard(request: Request):
    if not admin_logged_in(request):
        return RedirectResponse("/admin/login", status_code=303)
    applications = list_all_applications_db()
    token = csrf_token(request)
    cards = ""
    for a in applications:
        status_options = "".join(
            f'<option value="{s}" {"selected" if a["status"] == s else ""}>{s.title()}</option>'
            for s in STATUSES
        )
        cards += f"""
<div class="card">
<h3>{html.escape(str(a['job_title']))} — {html.escape(str(a['company']))}</h3>
<p><b>Application ID:</b> {a['id']}</p>
<p><b>Student:</b> {html.escape(str(a['student_name']))}</p>
<p><b>Email:</b> {html.escape(str(a['email'] or 'Not provided on older application'))}</p>
<p><b>Applied:</b> {html.escape(str(a['created_at']))}</p>
<form method="post" action="/admin/update-status">
<input type="hidden" name="csrf_token" value="{html.escape(token, quote=True)}">
<input type="hidden" name="application_id" value="{a['id']}">
<label>Application status</label><select name="status">{status_options}</select>
<button class="button" type="submit">Save Status</button></form>
</div>"""
    if not cards:
        cards = '<div class="card"><p>No applications have been submitted yet.</p></div>'
    content = f"""
<main class="container"><h1>Admin Dashboard</h1>
<p>Signed in as <b>{html.escape(str(request.session.get('admin_user_id', 'admin')))}</b>.</p>
<form method="post" action="/admin/logout">
<input type="hidden" name="csrf_token" value="{html.escape(token, quote=True)}">
<button class="button" type="submit">Logout</button></form>
<h2 style="margin-top:25px">Student Applications</h2>
<div class="cards">{cards}</div></main>"""
    return website_page("Admin Dashboard", content)


async def admin_update_status(request: Request):
    if not admin_logged_in(request):
        return RedirectResponse("/admin/login", status_code=303)
    form = await request.form()
    if not valid_csrf(request, str(form.get("csrf_token", ""))):
        return HTMLResponse("Invalid or expired form token. Please go back and try again.", status_code=403)
    try:
        application_id = int(form.get("application_id", "0"))
    except (TypeError, ValueError):
        return HTMLResponse("Invalid application ID.", status_code=400)
    status = str(form.get("status", "")).strip().lower()
    if status not in STATUSES:
        return HTMLResponse("Invalid application status.", status_code=400)
    result = update_application_db(application_id, status)
    if result is None:
        return HTMLResponse("Application not found.", status_code=404)
    return RedirectResponse("/admin", status_code=303)


async def admin_logout(request: Request):
    if not admin_logged_in(request):
        return RedirectResponse("/admin/login", status_code=303)
    form = await request.form()
    if not valid_csrf(request, str(form.get("csrf_token", ""))):
        return HTMLResponse("Invalid or expired form token.", status_code=403)
    request.session.clear()
    return RedirectResponse("/", status_code=303)


mcp_http_app = mcp.streamable_http_app(
    host="0.0.0.0",
    stateless_http=True,
    json_response=True,
)


@asynccontextmanager
async def lifespan(app: Starlette):
    if os.environ.get("RENDER") and not os.environ.get("SESSION_SECRET"):
        raise RuntimeError("Set SESSION_SECRET in Render environment variables.")
    init_db()
    async with mcp.session_manager.run():
        yield


session_secret = os.environ.get("SESSION_SECRET", "local-development-secret-change-this")
app = Starlette(
    routes=[
        Route("/", homepage),
        Route("/jobs", jobs_page),
        Route("/apply", apply_job, methods=["POST"]),
        Route("/applications", applications_page),
        Route("/interview-prep", interview_prep_page),
        Route("/admin/login", admin_login, methods=["GET", "POST"]),
        Route("/admin", admin_dashboard),
        Route("/admin/update-status", admin_update_status, methods=["POST"]),
        Route("/admin/logout", admin_logout, methods=["POST"]),
        Mount("/", app=mcp_http_app),
    ],
    middleware=[
        Middleware(
            SessionMiddleware,
            secret_key=session_secret,
            session_cookie="placemate_admin_session",
            same_site="lax",
            https_only=bool(os.environ.get("RENDER")),
            max_age=8 * 60 * 60,
        )
    ],
    lifespan=lifespan,
)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
    )
