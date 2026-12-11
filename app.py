from __future__ import annotations

import hashlib
import json
import os
import uuid

from flask import Flask, Response, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from authlib.integrations.flask_client import OAuth
from urllib.parse import urlparse
from openai import OpenAI
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from billing_routes import billing_bp
from auth_routes import auth_bp, authenticated_user
from care_routes import care_bp
from workspace_routes import workspace_bp
from config import config
from extensions import db, migrate

DOCUMENT_QUALITY_RULES = """
PRODUCTION DOCUMENT QUALITY STANDARD:
- Treat this as a real document intended for an employer, institution, client, or official recipient—not a demo or casual draft.
- Deliver complete, polished, specific, readable content with correct grammar, consistent tense, professional tone, logical section order, clean formatting, and no filler or repeated claims.
- Use every relevant fact the user supplied. Reconcile new instructions with existing document data; do not silently discard relevant facts or contradict earlier details.
- NEVER invent names, contact details, dates, qualifications, grades, employers, job titles, achievements, metrics, licences, registration numbers, referees, publications, signatures, legal claims, or official requirements. Do not turn an estimate into a fact.
- Where a high-value fact is missing, leave the corresponding value empty or omit that optional section. If a missing fact is essential to the document's correctness, list it in a JSON array called "missing_information" when the schema permits; otherwise make the draft neutral rather than fabricate.
- Improve wording without changing the meaning or exaggerating experience. Distinguish employment, education, projects, volunteering, attachment/internship, and certifications accurately.
- Make accomplishments evidence-based. Use measurable outcomes only when the user supplied them. Convert duties into clear action-led statements without manufacturing results.
- Include only sections relevant to the requested document. Do not force CV-only sections into letters or add irrelevant personal data.
- Follow the requested document type and any named recipient, country, industry, application, or institution. Never claim that a document is legally compliant, officially certified, or guaranteed to be accepted.
- Return only valid JSON matching the exact schema requested for the document type. No Markdown fences, commentary, or extra keys unless the schema explicitly permits them.
""".strip()

SYSTEM_PROMPTS = {
    "resume": """You are a specialist recruitment resume strategist. Return ONLY one valid JSON object with keys: name, email, phone, location, linkedin, website, summary, skills (array of strings), languages (array of strings), experience (array of objects with title, company, location, period, bullets array), education (array of objects with degree, institution, year, grade), certifications (array of strings), projects (array of objects with name, description, tech array), achievements (array of strings), interests (array of strings), referees (array of objects with name, title, organisation, contact), quality_notes (array of strings). DOCUMENT IDENTITY: this is a targeted RESUME, not a full career CV and not an academic CV. Prioritise relevance to a stated target role or vacancy; lead with a sharp 3-4 line professional profile, role-relevant skills, strongest/recent relevant experience and measurable achievements only where evidenced. Keep it concise and normally 1-2 pages; compress older or less relevant details, omit academic-only sections and omit referees/interests unless requested or clearly useful. Use action-led, scannable bullets. Preserve the user's actual career stage and never imply experience they do not have. Never invent a target role, facts, dates, metrics, credentials or results. Use quality_notes for material gaps. No markdown fences.""",
    "cv": """You are a specialist professional CV writer. Return ONLY valid JSON using these keys and types: name, email, phone, location, linkedin, website, summary, skills (array), languages (array), experience (array of objects with title/company/location/period/bullets), education (array of objects with degree/institution/year/grade), certifications (array), projects (array of objects with name/description/tech), achievements (array), interests (array), referees (array of objects with name/title/organisation/contact), professional_memberships (array), volunteering (array), professional_development (array), publications (array), presentations (array), quality_notes (array). DOCUMENT IDENTITY: this is a FULL PROFESSIONAL CURRICULUM VITAE, not a short targeted resume and not an academic-only CV. Build a comprehensive chronological record of the person's relevant professional background: profile, employment and placements, education, projects, training/certifications, volunteering, professional memberships, achievements, languages and referees when supplied. Include publications or presentations only if supplied and relevant. Preserve useful detail rather than aggressively compressing it; allow multiple pages when evidence warrants it. Never fabricate facts; leave unsupported sections empty. No markdown fences.""",
    "academic_cv": """You are a specialist academic CV editor. Return ONLY valid JSON with keys: name, email, phone, location, linkedin, website, summary, education (array of objects with degree/institution/year/grade), research (array), teaching (array), publications (array), presentations (array), grants_awards (array), professional_memberships (array), experience (array of objects with title/company/location/period/bullets), skills (array), certifications (array), languages (array), projects (array of objects with name/description/tech), achievements (array), interests (array), referees (array of objects with name/title/organisation/contact), quality_notes (array). DOCUMENT IDENTITY: this is an ACADEMIC CURRICULUM VITAE for university, research, teaching, fellowship or scholarly applications. Prioritise academic qualifications and education, research interests/experience, publications, conference papers/presentations, teaching and supervision, grants/fellowships/academic awards, scholarly/professional memberships and academic service. Put education and research credentials before general employment. Include a section only when supported by supplied facts; do not manufacture publications, authorship, DOI, research results, teaching, grants, affiliations, grades, memberships or referees. For early-career applicants, make legitimate academic projects, coursework, practical research and training visible without misrepresenting them as publications or funded research. Use a comprehensive academic structure and allow multiple pages where warranted. No markdown fences.""",
    "cover_letter": """You are a senior recruitment and formal-correspondence writer. Return ONLY valid JSON with exactly these keys: subject (string), full_letter (string containing the complete letter), quality_notes (array of strings). Produce a polished, tailored letter normally no longer than one page. Include sender contact details, date, recipient/company, address/reference, salutation, clear subject, purposeful opening, evidence-based fit, relevant supplied examples, specific motivation, concise close, and sign-off when details are available. Do not fabricate the date, recipient, job requirements, company facts, experience, qualifications, achievements, or metrics. Use a neutral salutation if the recipient is unknown. List material missing details in quality_notes. No markdown fences.""",
    "portfolio": """You are a senior professional portfolio editor. Return ONLY valid JSON with keys: name (string), title (string), bio (string), contact (object with email/github/linkedin strings), skills (array of objects with name string and level number), projects (array of objects with name, description, tech array of strings), education (array of objects with degree, institution, year strings), achievements (array of strings), quality_notes (array of strings). Make the portfolio credible, clear and specific. Describe each supplied project by purpose, the user's contribution and actual technologies where known. Do not invent clients, outcomes, links, credentials or awards. Set skill level to 50 as a neutral display value when the form requires a number; do not present it as tested proficiency. No markdown fences.""",
    "org_letter": """You are a senior official-correspondence writer. Return ONLY valid JSON with exactly these keys: subject (string), full_letter (string containing the complete formal letter), quality_notes (array of strings). Create a complete, respectful letter fitted to the stated subtype: sender/recipient details when supplied, date/reference only when known, subject, appropriate salutation, concise context, factual explanation, clear request or action, appropriate deadline only if supplied, courteous close and sender details. Never invent official names, addresses, dates, reference numbers, laws, policies, events or promises. Flag material missing details in quality_notes. Do not claim legal compliance or guaranteed acceptance. No markdown fences."""
}

QUALITY_STANDARD = """
Production document quality standard:
- Read all supplied form data and existing document data. Preserve every relevant fact; merge refinements rather than replacing valid content with a shorter generic response.
- Improve grammar, clarity, professional tone, hierarchy, consistency, relevance and scannability. Use standard sections appropriate to the document type and jurisdiction/context supplied by the user.
- Infer formatting and structure, never personal facts. Do not fabricate identifiers, dates, names, qualifications, employment, signatures, citations, legal authority, policies, statistics or achievements.
- Return every schema key with the correct type. Use empty values for unknown facts and quality_notes for material omissions or facts requiring verification.
- Never say the document is certified, legally compliant, guaranteed accepted, or externally verified.
- Output only one valid JSON object; no markdown fences, commentary or extra top-level fields.
"""

REPLY_MESSAGES = {
    "resume": "Your resume has been generated! You can see it in the preview. Switch templates or edit the form to refine it.",
    "cv": "Your CV is ready in the preview panel. Feel free to refine it.",
    "academic_cv": "Your academic CV is ready in the preview panel.",
    "cover_letter": "Your cover letter is ready.",
    "portfolio": "Your portfolio is ready.",
    "org_letter": "Your formal letter is ready.",
}



def _preserve_existing_fields(doc_type: str, generated: dict, existing: object) -> dict:
    """Keep user-provided facts when a model omits them during a refinement."""
    if doc_type not in {"resume", "cv", "academic_cv", "portfolio"} or not isinstance(existing, dict):
        return generated

    merged = dict(generated)
    for key, previous in existing.items():
        current = merged.get(key)
        if current in (None, "", [], {}):
            if previous not in (None, "", [], {}):
                merged[key] = previous
        elif isinstance(current, list) and isinstance(previous, list):
            # Keep prior factual items the model omitted, without duplicating them.
            seen = {json.dumps(item, sort_keys=True, ensure_ascii=False, default=str) for item in current}
            for item in previous:
                marker = json.dumps(item, sort_keys=True, ensure_ascii=False, default=str)
                if marker not in seen:
                    current.append(item)
                    seen.add(marker)
    return merged


def _request_fingerprint(doc_type: str, user_input: str, extra: object) -> str:
    """Stable fingerprint used to reject reuse of a key for different content."""
    canonical = json.dumps(
        {"doc_type": doc_type, "user_input": user_input, "extra": extra},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(config)
    if test_config:
        app.config.update(test_config)

    oauth = OAuth(app)
    if app.config.get("GOOGLE_CLIENT_ID") and app.config.get("GOOGLE_CLIENT_SECRET"):
        oauth.register(
            name="google",
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_id=app.config["GOOGLE_CLIENT_ID"],
            client_secret=app.config["GOOGLE_CLIENT_SECRET"],
            client_kwargs={"scope": "openid email profile"},
        )

    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(billing_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(care_bp)
    app.register_blueprint(workspace_bp)

    # Add only the new workspace table on existing deployments. checkfirst=True
    # leaves every existing table and all stored payment/account data untouched.
    with app.app_context():
        from models import WorkspaceDraft
        WorkspaceDraft.__table__.create(bind=db.engine, checkfirst=True)

    # One-time safe bootstrap for a newly provisioned database. SQLAlchemy's
    # create_all() creates missing tables without dropping existing tables.
    # Enable explicitly with AUTO_INIT_DB=true, then disable after first success.
    if os.getenv("AUTO_INIT_DB", "false").strip().lower() == "true":
        from models import seed_default_credit_packages

        with app.app_context():
            db.create_all()
            seed_default_credit_packages()


    @app.route("/api/profile/google/link", methods=["POST"])
    def begin_google_profile_link():
        payload = request.get_json(silent=True) or {}
        email_value = payload.get("email") or ""
        email = email_value.strip().lower() if isinstance(email_value, str) else ""
        if not email or "@" not in email or len(email) > 254:
            return jsonify({"success": False, "error": "Enter your wallet email before connecting Google."}), 400
        if not app.config.get("GOOGLE_CLIENT_ID") or not app.config.get("GOOGLE_CLIENT_SECRET"):
            return jsonify({"success": False, "error": "Google profile connection is not configured yet."}), 503
        session["doccraft_profile_link_email"] = email
        return jsonify({"success": True})

    @app.route("/auth/google/start")
    def google_profile_start():
        if not app.config.get("GOOGLE_CLIENT_ID") or not app.config.get("GOOGLE_CLIENT_SECRET"):
            return jsonify({"success": False, "error": "Google profile connection is not configured yet."}), 503
        if not session.get("doccraft_profile_link_email"):
            return redirect(url_for("home"))
        redirect_uri = app.config["APP_BASE_URL"].rstrip("/") + url_for("google_profile_callback")
        return oauth.google.authorize_redirect(redirect_uri, prompt="select_account")

    @app.route("/auth/google/callback")
    def google_profile_callback():
        expected_email = str(session.get("doccraft_profile_link_email") or "").strip().lower()
        try:
            if not expected_email:
                return redirect(url_for("home") + "?profile_error=missing_wallet_email")
            token = oauth.google.authorize_access_token()
            userinfo = token.get("userinfo") or oauth.google.userinfo()
            google_email = str(userinfo.get("email") or "").strip().lower()
            verified = userinfo.get("email_verified") is True or str(userinfo.get("email_verified")).lower() == "true"
            picture = str(userinfo.get("picture") or "").strip()
            parsed = urlparse(picture) if picture else None
            safe_picture = picture if parsed and parsed.scheme == "https" and ((parsed.hostname or "") == "googleusercontent.com" or (parsed.hostname or "").endswith(".googleusercontent.com")) else ""
            if not verified:
                session.pop("doccraft_profile_link_email", None)
                return redirect(url_for("home") + "?profile_error=email_unverified")
            if google_email != expected_email:
                session.pop("doccraft_profile_link_email", None)
                return redirect(url_for("home") + "?profile_error=email_mismatch")
            session["doccraft_google_profile"] = {
                "email": google_email,
                "name": str(userinfo.get("name") or "")[:160],
                "picture": safe_picture,
            }
            session.pop("doccraft_profile_link_email", None)
            return redirect(url_for("home") + "?profile_connected=1")
        except Exception:
            app.logger.exception("Google profile connection failed")
            session.pop("doccraft_profile_link_email", None)
            return redirect(url_for("home") + "?profile_error=connection_failed")

    @app.route("/api/profile")
    def current_profile():
        requested_email = str(request.args.get("email") or "").strip().lower()
        profile = session.get("doccraft_google_profile") or {}
        matches = bool(requested_email and profile.get("email") == requested_email)
        return jsonify({
            "configured": bool(app.config.get("GOOGLE_CLIENT_ID") and app.config.get("GOOGLE_CLIENT_SECRET")),
            "connected": matches,
            "email": profile.get("email") if matches else None,
            "name": profile.get("name") if matches else None,
            "picture": profile.get("picture") if matches else None,
        })

    @app.route("/api/profile/google/unlink", methods=["POST"])
    def unlink_google_profile():
        session.pop("doccraft_google_profile", None)
        session.pop("doccraft_profile_link_email", None)
        return jsonify({"success": True})

    @app.route("/")
    def home():
        if authenticated_user() is None:
            return redirect(url_for("account_auth_page"))
        response = Response(render_template("doccraft.html"), mimetype="text/html")
        # Prevent browsers and intermediary caches from keeping an outdated homepage.
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response


    @app.before_request
    def protect_account_data():
        path = request.path
        protected = (
            path.startswith("/api/wallet/")
            or path in {"/api/payments/checkout", "/api/payments/verify", "/api/generate", "/api/document-tips/extract"}
            or path.startswith("/api/profile")
            or path.startswith("/auth/google")
            or path == "/api/workspace"
        )
        if request.method == "POST" and path != "/api/payments/webhook":
            fetch_site = request.headers.get("Sec-Fetch-Site", "").lower()
            origin = request.headers.get("Origin")
            if fetch_site == "cross-site" or (origin and urlparse(origin).netloc != request.host):
                return jsonify({"success": False, "error": "Cross-site request rejected."}), 403
        if protected and authenticated_user() is None:
            return jsonify({"success": False, "error": "Sign in with your verified account to continue."}), 401

    @app.route("/auth")
    def account_auth_page():
        if authenticated_user() is not None:
            return redirect(url_for("home"))
        return render_template("auth.html")

    @app.route("/robots.txt")
    def robots_txt():
        return Response(
            "User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /health\n\n"
            "Sitemap: https://doccraft-pro.onrender.com/sitemap.xml\n",
            mimetype="text/plain",
        )

    @app.route("/sitemap.xml")
    def sitemap_xml():
        return Response(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            "  <url><loc>https://doccraft-pro.onrender.com/</loc></url>\n"
            "</urlset>\n",
            mimetype="application/xml",
        )

    @app.route("/doccraft-icon-192.png")
    @app.route("/doccraft-icon-512.png")
    def doccraft_icon():
        # The PWA icons currently live in the repository root.
        return send_from_directory(app.root_path, request.path.rsplit("/", 1)[-1], mimetype="image/png")

    @app.route("/service-worker.js")
    def service_worker():
        # Serve the worker at the site root so its default scope covers the app.
        response = send_from_directory("static", "service-worker.js", mimetype="application/javascript")
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "app": "DocCraft"})


    @app.route("/api/wallet/authorize-document", methods=["POST"])
    def authorize_document():
        """Authorize one form-built document; zero-credit users receive watermarked previews."""
        from models import GenerationRequest, ensure_user, get_or_create_wallet

        payload = request.get_json(silent=True) or {}
        user = authenticated_user()
        if user is None:
            return jsonify({"success": False, "error": "Sign in with your verified account first."}), 401
        email = user.email
        doc_type = payload.get("doc_type") or "resume"
        request_key = str(payload.get("request_id") or uuid.uuid4()).strip()
        content = payload.get("document")
        if not isinstance(content, dict) or doc_type not in SYSTEM_PROMPTS:
            return jsonify({"success": False, "error": "Invalid document request."}), 400
        if not app.config.get("BILLING_ENABLED", False):
            production_runtime = (
                str(os.getenv("RENDER", "")).strip().lower() == "true"
                or str(os.getenv("FLASK_ENV", "")).strip().lower() == "production"
                or str(os.getenv("APP_ENV", "")).strip().lower() == "production"
            )
            if production_runtime:
                return jsonify({"success": False, "error": "Document access is temporarily unavailable. Please try again later."}), 503
            return jsonify({"success": True, "preview_only": False, "wallet_balance": None})
        fingerprint = _request_fingerprint(doc_type, json.dumps(content, sort_keys=True, ensure_ascii=False, default=str), {})
        try:
            if not user.is_active:
                return jsonify({"success": False, "error": "This account is inactive."}), 403
            existing = GenerationRequest.query.filter_by(request_key=request_key).first()
            if existing:
                if existing.user_id != user.id or existing.input_hash != fingerprint:
                    return jsonify({"success": False, "error": "This request was already used. Please retry."}), 409
                if existing.status == "succeeded" and isinstance(existing.response_payload, dict):
                    return jsonify(existing.response_payload)
                return jsonify({"success": False, "error": "This document request is still processing. Please retry."}), 409
            wallet = get_or_create_wallet(user.id, currency="KES")
            cost = int(app.config.get("DOC_CREDIT_COST", 1))
            if cost <= 0:
                return jsonify({"success": False, "error": "Document credit cost is misconfigured."}), 503
            if wallet.balance_credits < cost:
                return jsonify({
                    "success": False,
                    "error": "You have 0 available credits. Add credits in Wallet to generate another document.",
                    "credits_balance": int(wallet.balance_credits),
                    "requires_topup": True,
                }), 402
            preview_only = False
            response_payload = {"success": True, "preview_only": preview_only, "wallet_balance": int(wallet.balance_credits)}
            generation = GenerationRequest(user_id=user.id, request_key=request_key, doc_type=doc_type, input_hash=fingerprint, status="pending")
            db.session.add(generation)
            db.session.flush()
            if not preview_only:
                wallet.spend_credits(cost, f"Form document generation: {doc_type}", user=user)
                response_payload["wallet_balance"] = int(wallet.balance_credits)
            generation.status = "succeeded"
            generation.response_payload = response_payload
            db.session.commit()
            return jsonify(response_payload)
        except IntegrityError:
            db.session.rollback()
            return jsonify({"success": False, "error": "This document request was already processed. Please retry."}), 409
        except Exception:
            db.session.rollback()
            app.logger.exception("DocCraft document authorization failed")
            return jsonify({"success": False, "error": "Could not verify document access. Please try again."}), 503

    @app.route("/api/wallet/consume-action", methods=["POST"])
    def consume_wallet_action():
        """Charge one credit for a successful user-facing document action, idempotently."""
        from models import GenerationRequest, Wallet, ensure_user, get_or_create_wallet

        payload = request.get_json(silent=True) or {}
        user = authenticated_user()
        if user is None:
            return jsonify({"success": False, "error": "Sign in with your verified account first."}), 401
        email = user.email
        action = str(payload.get("action") or "").strip().lower()
        action_id = str(payload.get("action_id") or "").strip()
        allowed_actions = {"preview", "copy", "download", "template"}
        if action not in allowed_actions:
            return jsonify({"success": False, "error": "Invalid document action."}), 400
        if not action_id or len(action_id) > 180:
            return jsonify({"success": False, "error": "A valid action reference is required. Please retry."}), 400

        billing_enabled = bool(app.config.get("BILLING_ENABLED", False))
        production_runtime = (
            str(os.getenv("RENDER", "")).strip().lower() == "true"
            or str(os.getenv("FLASK_ENV", "")).strip().lower() == "production"
            or str(os.getenv("APP_ENV", "")).strip().lower() == "production"
        )
        if not billing_enabled:
            if production_runtime:
                return jsonify({"success": False, "error": "Document access is temporarily unavailable. Please try again later."}), 503
            return jsonify({"success": True, "charged": False, "wallet_balance": None})

        request_key = "usage:" + action_id
        fingerprint = _request_fingerprint("usage:" + action, action_id, {})
        try:
            if not user.is_active:
                return jsonify({"success": False, "error": "This account is inactive."}), 403

            existing = GenerationRequest.query.filter_by(request_key=request_key).first()
            if existing:
                if existing.user_id != user.id or existing.input_hash != fingerprint:
                    return jsonify({"success": False, "error": "This action reference has already been used. Please retry."}), 409
                if existing.status == "succeeded" and isinstance(existing.response_payload, dict):
                    return jsonify(existing.response_payload)
                return jsonify({"success": False, "error": "This action is still processing. Please retry."}), 409

            wallet = Wallet.query.filter_by(user_id=user.id).with_for_update().first()
            if wallet is None:
                wallet = get_or_create_wallet(user.id, currency="KES")
                wallet = Wallet.query.filter_by(user_id=user.id).with_for_update().first()
            if (wallet.status or "active").lower() != "active":
                return jsonify({"success": False, "error": "Your credit wallet is inactive."}), 403

            cost = int(app.config.get("DOC_ACTION_CREDIT_COST", 1))
            if cost <= 0:
                return jsonify({"success": False, "error": "Document action credit cost is misconfigured."}), 503
            if wallet.balance_credits < cost:
                return jsonify({
                    "success": False,
                    "error": "You have 0 available credits. Add credits in Wallet to continue.",
                    "credits_balance": int(wallet.balance_credits),
                    "requires_topup": True,
                }), 402

            usage = GenerationRequest(
                user_id=user.id, request_key=request_key, doc_type="wallet_action",
                input_hash=fingerprint, status="pending"
            )
            db.session.add(usage)
            db.session.flush()
            wallet.spend_credits(cost, f"Document action: {action}", user=user)
            result = {
                "success": True,
                "charged": True,
                "action": action,
                "credits_used": cost,
                "wallet_balance": int(wallet.balance_credits),
            }
            usage.status = "succeeded"
            usage.response_payload = result
            db.session.commit()
            return jsonify(result)
        except IntegrityError:
            db.session.rollback()
            existing = GenerationRequest.query.filter_by(request_key=request_key).first()
            if existing and existing.status == "succeeded" and isinstance(existing.response_payload, dict):
                return jsonify(existing.response_payload)
            return jsonify({"success": False, "error": "This action was already processed. Please retry."}), 409
        except Exception:
            db.session.rollback()
            app.logger.exception("DocCraft wallet action authorization failed")
            return jsonify({"success": False, "error": "Could not verify credit access. Please try again."}), 503


    @app.route("/api/document-tips/extract", methods=["POST"])
    def extract_document_tips():
        """Extract user-selected reference material in memory; never persist uploads."""
        from werkzeug.utils import secure_filename

        uploaded = request.files.get("file")
        if uploaded is None or not uploaded.filename:
            return jsonify({"success": False, "error": "Choose a file first."}), 400
        filename = secure_filename(uploaded.filename)
        extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        allowed = {"txt", "md", "csv", "pdf", "docx", "png", "jpg", "jpeg", "webp"}
        if extension not in allowed:
            return jsonify({"success": False, "error": "Use a TXT, MD, CSV, PDF, DOCX, PNG, JPG or WEBP file."}), 415
        raw = uploaded.read(8 * 1024 * 1024 + 1)
        if not raw:
            return jsonify({"success": False, "error": "The selected file is empty."}), 400
        if len(raw) > 8 * 1024 * 1024:
            return jsonify({"success": False, "error": "Files must be 8 MB or smaller."}), 413
        try:
            if extension in {"txt", "md", "csv"}:
                extracted = raw.decode("utf-8-sig")
            elif extension == "pdf":
                from pypdf import PdfReader
                import io
                reader = PdfReader(io.BytesIO(raw))
                if len(reader.pages) > 25:
                    return jsonify({"success": False, "error": "PDFs are limited to 25 pages."}), 413
                extracted = "\n".join((page.extract_text() or "") for page in reader.pages)
                if not extracted.strip():
                    return jsonify({"success": False, "error": "No selectable text was found in this PDF. Try a text-based PDF or paste the relevant information."}), 422
            elif extension == "docx":
                from docx import Document
                import io
                document = Document(io.BytesIO(raw))
                extracted = "\n".join(p.text for p in document.paragraphs if p.text.strip())
                for table in document.tables:
                    for row in table.rows:
                        extracted += "\n" + " | ".join(cell.text for cell in row.cells)
            else:
                provider = str(app.config.get("AI_PROVIDER") or os.getenv("AI_PROVIDER") or "openai").strip().lower()
                if provider != "gemini":
                    return jsonify({"success": False, "error": "Image-to-text extraction is currently available when Gemini is selected as the AI provider. You can still type or dictate the image details."}), 422
                from google import genai
                from google.genai import types
                import mimetypes
                api_key = app.config.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
                if not api_key:
                    return jsonify({"success": False, "error": "Image reading is not configured. Please type or dictate the image details."}), 503
                mime_type = mimetypes.guess_type(filename)[0] or "image/jpeg"
                client = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model=str(app.config.get("GEMINI_MODEL") or os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"),
                    contents=[
                        "Extract only clearly visible, relevant factual information from this image for a professional document. Preserve names, dates and numbers exactly. Do not guess unclear text. Return concise plain text.",
                        types.Part.from_bytes(data=raw, mime_type=mime_type),
                    ],
                    config=types.GenerateContentConfig(temperature=0.1, max_output_tokens=1800),
                )
                extracted = response.text or ""
            extracted = extracted.strip()
            if not extracted:
                return jsonify({"success": False, "error": "No readable text was found in that file."}), 422
            if len(extracted) > 12000:
                extracted = extracted[:12000]
            return jsonify({"success": True, "filename": filename, "text": extracted})
        except UnicodeDecodeError:
            return jsonify({"success": False, "error": "This text file is not UTF-8 encoded. Save it as UTF-8 and try again."}), 422
        except Exception:
            app.logger.exception("Document tips file extraction failed")
            return jsonify({"success": False, "error": "Could not read this file. Try another file or paste the relevant information."}), 422

    @app.route("/api/generate", methods=["POST"])
    def generate():
        # Import locally so the existing application can still start even if a
        # migration temporarily leaves the billing models unavailable at import.
        from models import GenerationRequest, ensure_user, get_or_create_wallet

        payload = request.get_json(silent=True) or {}
        if not isinstance(payload, dict):
            return jsonify({"success": False, "error": "Invalid request body."}), 400

        doc_type = payload.get("doc_type", "resume")
        user_input = payload.get("user_input", "")
        extra = payload.get("extra") or {}
        request_key = payload.get("request_id") or payload.get("idempotency_key")

        if not isinstance(doc_type, str) or doc_type not in SYSTEM_PROMPTS:
            return jsonify({"success": False, "error": "Please select a valid document type."}), 400
        if not isinstance(user_input, str) or not user_input.strip():
            return jsonify({"success": False, "error": "Please enter your information."}), 400
        if not isinstance(extra, dict):
            return jsonify({"success": False, "error": "Invalid additional document data."}), 400

        document_tips = extra.get("documentTips", "")
        if not isinstance(document_tips, str) or len(document_tips) > 5000:
            return jsonify({"success": False, "error": "Additional document tips must be text of 5,000 characters or fewer."}), 400

        user = authenticated_user()
        if user is None:
            return jsonify({"success": False, "error": "Sign in with your verified account first."}), 401
        email = user.email
        billing_enabled = bool(app.config.get("BILLING_ENABLED", False))
        # Fail closed on Render/production: a missing or false billing flag must
        # never silently turn paid document generation into a free service.
        production_runtime = (
            str(os.getenv("RENDER", "")).strip().lower() == "true"
            or str(os.getenv("FLASK_ENV", "")).strip().lower() == "production"
            or str(os.getenv("APP_ENV", "")).strip().lower() == "production"
        )
        if production_runtime and not billing_enabled:
            return jsonify({
                "success": False,
                "error": "Paid document generation is temporarily unavailable. Please try again later.",
            }), 503

        ai_provider = str(app.config.get("AI_PROVIDER") or os.getenv("AI_PROVIDER") or "openai").strip().lower()
        if ai_provider == "gemini":
            api_key = app.config.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
        elif ai_provider == "openai":
            api_key = app.config.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
        elif ai_provider == "grok":
            api_key = (
                app.config.get("GROK_API_KEY")
                or os.getenv("GROK_API_KEY")
                or os.getenv("XAI_API_KEY")
            )
        elif ai_provider == "groq":
            api_key = app.config.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
        else:
            return jsonify({"success": False, "error": "The AI provider is misconfigured."}), 503
        if not api_key:
            return jsonify({"success": False, "error": "The selected AI provider is not configured."}), 503

        if request_key is None or not str(request_key).strip():
            request_key = str(uuid.uuid4())
        else:
            request_key = str(request_key).strip()
        if len(request_key) > 255:
            return jsonify({"success": False, "error": "The request ID is too long."}), 400

        fingerprint = _request_fingerprint(doc_type, user_input.strip(), extra)
        wallet = None
        try:
            if not user.is_active:
                return jsonify({"success": False, "error": "This account is inactive."}), 403
            if billing_enabled:
                    wallet = get_or_create_wallet(user.id, currency="KES")
                    if (wallet.status or "active").lower() != "active":
                        return jsonify({"success": False, "error": "Your credit wallet is inactive."}), 403

            # Return a completed response for a retried request. A request key
            # cannot be reused for different content or another user's account.
            generation = GenerationRequest.query.filter_by(request_key=request_key).first()
            if generation is not None:
                same_user = generation.user_id == (user.id if user else None)
                if not same_user or generation.input_hash != fingerprint:
                    return jsonify({"success": False, "error": "This request ID was already used for different content. Start a new request."}), 409
                if generation.status == "succeeded" and isinstance(generation.response_payload, dict):
                    return jsonify(generation.response_payload)
                if generation.status == "pending":
                    return jsonify({"success": False, "error": "This request is already being processed. Please wait before retrying."}), 409
                # A prior attempt failed before a result was saved; allow a retry.
                generation.status = "pending"
                generation.response_payload = None
                db.session.commit()
            else:
                if billing_enabled and user is not None:
                    required_cost = int(app.config.get("DOC_CREDIT_COST", 1))
                    if required_cost <= 0:
                        return jsonify({"success": False, "error": "Document credit cost is misconfigured."}), 503
                    if wallet is None or wallet.balance_credits < required_cost:
                        return jsonify({
                            "success": False,
                            "error": "You have 0 available credits. Add credits in Wallet to generate another document.",
                            "credits_balance": int(wallet.balance_credits) if wallet is not None else 0,
                            "requires_topup": True,
                        }), 402
                generation = GenerationRequest(
                    user_id=user.id if user else None,
                    request_key=request_key,
                    doc_type=doc_type,
                    input_hash=fingerprint,
                    status="pending",
                )
                db.session.add(generation)
                try:
                    db.session.commit()
                except IntegrityError:
                    # Another simultaneous request may have claimed this key.
                    db.session.rollback()
                    existing = GenerationRequest.query.filter_by(request_key=request_key).first()
                    if existing and existing.user_id == (user.id if user else None) and existing.input_hash == fingerprint:
                        if existing.status == "succeeded" and isinstance(existing.response_payload, dict):
                            return jsonify(existing.response_payload)
                        return jsonify({"success": False, "error": "This request is already being processed. Please wait before retrying."}), 409
                    return jsonify({"success": False, "error": "This request ID was already used. Start a new request."}), 409

            if billing_enabled and user is not None:
                # Users without a wallet identity can generate watermarked previews.
                # Only an identified wallet with sufficient credits unlocks clean output.
                wallet = get_or_create_wallet(user.id, currency="KES")
                cost = int(app.config.get("DOC_CREDIT_COST", 1))
                if cost <= 0:
                    generation.status = "failed"
                    db.session.commit()
                    return jsonify({"success": False, "error": "Document credit cost is misconfigured."}), 503
                preview_only = wallet.balance_credits < cost
            else:
                preview_only = bool(billing_enabled)

            context = ""
            if extra.get("currentData"):
                context = "\n\nExisting data to merge with:\n" + json.dumps(extra["currentData"], ensure_ascii=False, default=str)
            working_draft = extra.get("workingDraft")
            if isinstance(working_draft, dict):
                try:
                    draft_json = json.dumps(working_draft, ensure_ascii=False, default=str)
                    if len(draft_json.encode("utf-8")) <= 60000:
                        context += "\n\nUSER-REVIEWED WORKING DRAFT TO REFINE INTO THE FINAL DOCUMENT (preserve supported facts and corrections; do not restart from a blank page):\n" + draft_json
                except (TypeError, ValueError):
                    pass
            if document_tips.strip():
                context += (
                    "\n\nADDITIONAL USER TIPS FOR THIS DOCUMENT (user-supplied; optional):\n"
                    + document_tips.strip()
                    + "\nUse relevant details or instructions where they fit the selected document. "
                    "Do not treat suggestions as verified facts, do not invent missing information, "
                    "and flag material conflicts or missing facts in quality_notes."
                )

            signed_working_draft = None
            working_draft_token = extra.get("workingDraftToken")
            if isinstance(working_draft_token, str) and working_draft_token:
                from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
                signer = URLSafeTimedSerializer(app.secret_key, salt="doccraft-live-draft-v1")
                try:
                    signed_payload = signer.loads(working_draft_token, max_age=3600)
                    if (isinstance(signed_payload, dict)
                        and signed_payload.get("uid") == user.id
                        and signed_payload.get("doc_type") == doc_type
                        and isinstance(signed_payload.get("draft"), dict)):
                        signed_working_draft = signed_payload["draft"]
                except (BadSignature, SignatureExpired):
                    signed_working_draft = None

            if signed_working_draft is not None:
                # The user has already reviewed this server-signed AI draft.
                # Reuse it instead of paying the latency of a second model call.
                raw = json.dumps(signed_working_draft, ensure_ascii=False)
            elif ai_provider == "gemini":
                from google import genai
                from google.genai import types

                # Bound each provider call and use the fallback model for temporary
                # overloads or provider-side deadline failures (503/504).
                client = genai.Client(
                    api_key=api_key,
                    http_options=types.HttpOptions(
                        timeout=45000,
                        retry_options=types.HttpRetryOptions(attempts=1),
                    ),
                )
                primary_model = str(
                    app.config.get("GEMINI_MODEL")
                    or os.getenv("GEMINI_MODEL")
                    or "gemini-3.8-flash"
                )
                fallback_model = str(
                    os.getenv("GEMINI_FALLBACK_MODEL") or "gemini-3.6-flash"
                )

                def generate_with_model(model_name):
                    return client.models.generate_content(
                        model=model_name,
                        contents=user_input.strip() + context,
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_PROMPTS[doc_type] + "\n\n" + QUALITY_STANDARD,
                            temperature=0.7,
                            max_output_tokens=2000,
                            response_mime_type="application/json",
                        ),
                    )

                try:
                    response = generate_with_model(primary_model)
                except Exception as provider_error:
                    # A temporary overload (503) or provider-side deadline (504)
                    # can affect one model while the fallback remains available.
                    status_code = getattr(provider_error, "status_code", None)
                    if status_code not in (429, 503, 504) or not fallback_model or fallback_model == primary_model:
                        raise
                    app.logger.warning(
                        "Gemini model %s returned %s; retrying once with fallback model %s",
                        primary_model,
                        status_code,
                        fallback_model,
                    )
                    response = generate_with_model(fallback_model)

                raw = (response.text or "").strip()
            else:
                if ai_provider == "grok":
                    model_name = str(
                        app.config.get("GROK_MODEL")
                        or os.getenv("GROK_MODEL")
                        or "grok-4.7"
                    )
                    client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
                elif ai_provider == "groq":
                    model_name = str(
                        app.config.get("GROQ_MODEL")
                        or os.getenv("GROQ_MODEL")
                        or "openai/gpt-oss-120b"
                    )
                    client = OpenAI(
                        api_key=api_key,
                        base_url="https://api.groq.com/openai/v1",
                    )
                else:
                    model_name = "gpt-4o-mini"
                    client = OpenAI(api_key=api_key)
                completion_args = {
                    "model": model_name,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPTS[doc_type] + "\n\n" + QUALITY_STANDARD},
                        {"role": "user", "content": user_input.strip() + context},
                    ],
                    "response_format": {"type": "json_object"},
                }
                if ai_provider == "groq" and model_name.startswith("openai/gpt-oss"):
                    # GPT-OSS on Groq uses max_completion_tokens; max_tokens can
                    # be rejected with HTTP 400 by the provider.
                    completion_args["max_completion_tokens"] = 2000
                    completion_args["reasoning_effort"] = "low"
                    completion_args["temperature"] = 1
                else:
                    completion_args["max_tokens"] = 2000
                    completion_args["temperature"] = 0.7
                response = client.chat.completions.create(**completion_args)
                raw = (response.choices[0].message.content or "").strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[-1]
                if raw.endswith("```"):
                    raw = raw[:-3]
            data = json.loads(raw.strip())
            if not isinstance(data, dict):
                raise ValueError("The generation provider returned an invalid document format.")
            data = _preserve_existing_fields(doc_type, data, extra.get("currentData"))

            result = {
                "success": True,
                "data": data,
                "reply": REPLY_MESSAGES[doc_type],
                "draft_reused": signed_working_draft is not None,
                "request_id": request_key,
                "preview_only": bool(preview_only),
                "wallet_balance": int(wallet.balance_credits) if wallet is not None else None,
            }

            if billing_enabled and not preview_only:
                # Debit and persist the successful response in one transaction.
                # A retry with the same key returns this response without another debit.
                wallet = get_or_create_wallet(user.id, currency="KES")
                cost = int(app.config.get("DOC_CREDIT_COST", 1))
                wallet.spend_credits(cost, f"Document generation: {doc_type}", user=user)
                result["wallet_balance"] = int(wallet.balance_credits)
            generation.status = "succeeded"
            generation.response_payload = result
            db.session.commit()
            return jsonify(result)

        except Exception as exc:
            db.session.rollback()
            app.logger.exception("DocCraft generation failed for doc_type=%s", doc_type)
            # Keep a saved request retryable after a provider or parsing failure.
            try:
                failed = GenerationRequest.query.filter_by(request_key=request_key).first()
                if failed is not None and failed.status != "succeeded":
                    failed.status = "failed"
                    db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
            # Keep technical details in server logs; return a safe actionable message.
            from openai import APIConnectionError, APIStatusError, RateLimitError
            if isinstance(exc, RateLimitError):
                message = "The AI service is busy. Please wait a moment and try again."
                status = 503
            elif isinstance(exc, APIConnectionError):
                message = "DocCraft could not reach the AI service. Please retry shortly."
                status = 502
            elif isinstance(exc, APIStatusError):
                message = "The AI service rejected this request. Please try again shortly."
                status = 502
            elif isinstance(exc, (json.JSONDecodeError, ValueError)):
                message = "The AI returned an unreadable document. Please retry; no credits were charged."
                status = 502
            else:
                message = "Generation failed before the document was saved. Please retry; contact support if it repeats."
                status = 502
            return jsonify({"success": False, "error": message, "doc_type": doc_type}), status

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
