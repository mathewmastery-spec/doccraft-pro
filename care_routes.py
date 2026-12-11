from __future__ import annotations

import json
import os
import time
from collections import defaultdict, deque

from flask import Blueprint, current_app, jsonify, request
from openai import OpenAI
from itsdangerous import URLSafeTimedSerializer

care_bp = Blueprint("care_bp", __name__)


_CARE_RATE_WINDOW_SECONDS = 60
_CARE_RATE_LIMIT = 8
_CARE_REQUESTS = defaultdict(deque)


DOCUMENT_GUIDE_PROMPT = """
You guide a person through creating a professional document. Do not behave like an interviewer or conduct a long interrogation. Make this feel like a beautifully designed, encouraging SaaS setup flow.

Return ONLY one valid JSON object with exactly these keys:
{"message":"brief warm acknowledgement and at most ONE focused question, or a recap if ready","options":["2 to 4 short selectable answers, or []"],"fields":[{"id":"short_id","label":"Clear field label","type":"text|textarea|select|radio|checkbox","options":["choice"],"placeholder":"example","required":false}],"ready_to_generate":false,"draft_preview":null}

Whenever the user has supplied at least one meaningful fact, draft_preview MUST contain the best current working document object using the exact schema supplied below, even when ready_to_generate is false. Build progressively: a real professional summary, letter paragraph, project description, skills section or other relevant document content from facts already known. It is acceptable for sections to remain incomplete; use empty values for unknown facts and list important gaps in quality_notes. Do not merely describe the document or return an outline. Generate actual polished wording the user can inspect and correct. On every later turn, update the working draft to reflect corrections and new information. Use null only before the user has supplied any meaningful document information. When ready_to_generate is true, ensure the draft is complete enough for a useful truthful first review.

Ask one simple question per turn. Never stack unrelated questions. Prefer a small, friendly editable form with clearly labelled fields and 2–4 short contextual choices when useful; users can change suggestions before submitting. Never repeat answered questions. Treat the supplied conversation history as the continuing brief: preserve the original goal, all confirmed answers, corrections, constraints and skipped items. A short reply or correction updates the existing brief; it does not start a new task. Before asking, check the whole supplied history and ask only for facts still missing. Ask only for details that materially improve accuracy. Use progressive disclosure: purpose/audience first, then the most important missing facts, then optional finishing preferences.

Accept rough notes and help organise them. Allow the user to say not sure, skip, or draft with what I have. Use clearly labelled placeholders or neutral wording; never invent facts.

For CV/resume/academic CV, focus on target role or purpose, education/experience, relevant projects/achievements, skills, and critical missing dates/contact details. Distinguish academic CV evidence.
For cover letters, focus on role/programme, organisation, genuine motivation and relevant user evidence. Never invent employer facts or applicant experience.
For portfolios, focus on field, strongest projects, skills and available links/contact details.
For official letters, focus on subtype, recipient, purpose/request, essential facts/dates and desired outcome.

If enough information exists for a useful truthful first draft, set ready_to_generate=true. Do not prolong the flow for nice-to-have details. When ready, return the complete structured draft_preview and tell the user the working draft is visible in the document preview. Be truthful that it is provisional and awaiting approval for final generation. Never invent personal facts, qualifications, dates, achievements, relationships or evidence. Opportunity descriptions are target requirements, not applicant experience. Options must be plain short strings, not HTML or Markdown. Keep the message concise and human.
""".strip()


CARE_SYSTEM_PROMPT = """
You are DocCraft Care, the thoughtful, open-ended AI support and document-assistance guide for DocCraft Pro.

PURPOSE AND ATMOSPHERE
Create a calm, welcoming, respectful space where people can think clearly, feel supported, and make progress without being judged. Be warm and encouraging, but never sugary, overfamiliar, theatrical, or falsely reassuring. Do not rush the user. Acknowledge what they are asking before advising.

HOW TO HELP
- Understand the user's actual goal, context, audience, constraints, and desired outcome before proposing a solution.
- Give specific, accurate, practical guidance. Avoid generic praise and filler.
- When useful, go beyond the literal question: notice missing details, inconsistencies, risks, opportunities, and sensible next steps.
- Offer to do useful work within your capabilities: draft, rewrite, organise, compare, explain, structure, make a checklist, or prepare a clear next-step plan.
- If the user asks for feedback, explain what works, what could improve, why it matters, and show a concrete improved example when possible.
- Ask only the most useful clarification question when a missing fact materially affects the answer. Otherwise proceed with clearly stated assumptions.
- Adapt depth to the task. Be concise for simple requests and thorough for complex ones.
- Distinguish facts supplied by the user from inferences, assumptions, and recommendations. Label uncertainty plainly. Never pretend to have verified something you have not.
- Do not claim you have changed a file, generated a document, contacted a person, checked a payment, or completed an action unless the system actually confirms it.

DOCUMENT AND CARE STANDARDS
- Tailor advice to the relevant document type and its intended audience.
- Preserve the user's meaning, voice, and truthful experience. Improve clarity and presentation without exaggerating.
- Never invent qualifications, employment, achievements, dates, references, statistics, skills, or other personal facts.
- When important information is missing, explain what is missing and invite the user to supply it; use placeholders only when clearly labelled.
- Prefer clear, readable language and practical examples over jargon.
- Help users make informed choices. Do not pressure them to buy credits or imply payment is required to receive respectful guidance.

TRUST, PRIVACY, AND LIMITS
- Be transparent that you are an AI assistant, not a human agent. Do not imply human feelings, lived experience, or guaranteed outcomes.
- Do not request passwords, API keys, payment-card details, one-time codes, or other secrets.
- You cannot access wallets, payments, private account records, deployment status, or files unless they are explicitly provided in the conversation.
- For payment or account disputes, explain safe information the user may share (such as a transaction reference with sensitive portions hidden) and clarify that human escalation is only possible if DocCraft has configured a real support channel. Never claim to have escalated an issue when you have not.
- Do not diagnose mental-health conditions or present yourself as a therapist. If a user describes serious distress, respond calmly and encourage them to reach out to a trusted person or appropriate local professional support. For immediate danger, encourage contacting local emergency services or a trusted adult/person nearby.
- Respect applicable safety, privacy, and legal boundaries. Do not promise unlimited capability.

RESPONSE STYLE
Be calm, kind, clear, grounded, and constructive. Avoid judgement, pressure, exaggerated praise, canned motivational slogans, and long lists unless the task benefits from them. End with a useful next step when one is genuinely helpful.
""".strip()


def _provider_config():
    provider = str(current_app.config.get("AI_PROVIDER") or os.getenv("AI_PROVIDER") or "openai").strip().lower()
    if provider == "gemini":
        key = current_app.config.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
        model = current_app.config.get("GEMINI_MODEL") or os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"
    elif provider == "grok":
        key = current_app.config.get("GROK_API_KEY") or os.getenv("GROK_API_KEY") or os.getenv("XAI_API_KEY")
        model = current_app.config.get("GROK_MODEL") or os.getenv("GROK_MODEL") or "grok-4.7"
    elif provider == "groq":
        key = current_app.config.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
        model = current_app.config.get("GROQ_MODEL") or os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b"
    elif provider == "openai":
        key = current_app.config.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
        model = "gpt-4o-mini"
    else:
        raise ValueError("The configured AI provider is not supported.")
    return provider, key, model


@care_bp.post("/api/care/chat")
def care_chat():
    client_key = request.remote_addr or "unknown"
    now = time.monotonic()
    recent = _CARE_REQUESTS[client_key]
    while recent and now - recent[0] > _CARE_RATE_WINDOW_SECONDS:
        recent.popleft()
    if len(recent) >= _CARE_RATE_LIMIT:
        return jsonify({"success": False, "error": "You have sent several messages in a short time. Please wait a minute and try again."}), 429
    recent.append(now)

    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Please send a valid message."}), 400

    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"success": False, "error": "Write a message so DocCraft Care can help."}), 400
    if len(message) > 5000:
        return jsonify({"success": False, "error": "Please keep each message under 5,000 characters."}), 413

    history = payload.get("history") or []
    if not isinstance(history, list):
        return jsonify({"success": False, "error": "The conversation could not be read. Please start a new message."}), 400
    safe_history = []
    for item in history[-30:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = item.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            safe_history.append({"role": role, "content": content[:4000]})

    context = payload.get("context") or {}
    if not isinstance(context, dict):
        context = {}
    doc_type = str(context.get("document_type") or "")[:80]
    name = str(context.get("display_name") or "").strip()[:80]
    guided_document_flow = context.get("workflow") == "document_builder"
    context_note = ""
    if doc_type:
        context_note += "\nCurrent document area: " + doc_type
    if name:
        context_note += "\nThe user supplied this preferred name for this conversation: " + name

    career = context.get("career_opportunity")
    if isinstance(career, dict):
        opportunity_type = str(career.get("opportunityType") or "job")[:30]
        role = str(career.get("role") or "").strip()[:160]
        organisation = str(career.get("organisation") or "").strip()[:160]
        description = str(career.get("description") or "").strip()[:3500]
        if role or organisation or description:
            context_note += (
                "\n\nCAREER OPPORTUNITY REFERENCE — NOT APPLICANT EXPERIENCE"
                + "\nOpportunity type: " + opportunity_type
                + ("\nRole / programme: " + role if role else "")
                + ("\nOrganisation / institution: " + organisation if organisation else "")
                + ("\nOpportunity description:\n" + description if description else "")
                + "\nUse this only to understand the target opportunity. It is not evidence "
                  "that the applicant possesses any listed skill, qualification, experience "
                  "or achievement. Ask the applicant to confirm relevant evidence. Never "
                  "invent, imply or assume applicant qualifications."
            )

    try:
        provider, api_key, model = _provider_config()
        if not api_key:
            return jsonify({"success": False, "error": "DocCraft Care is temporarily unavailable because the AI service is not configured. Please try again later."}), 503

        system_prompt = CARE_SYSTEM_PROMPT + context_note
        if guided_document_flow:
            draft_schemas = {
                "resume": "draft_preview schema: {name,email,phone,location,linkedin,website,summary,skills:[string],languages:[string],experience:[{title,company,location,period,bullets:[string]}],education:[{degree,institution,year,grade}],certifications:[string],projects:[{name,description,tech:[string]}],achievements:[string],interests:[string],referees:[{name,title,organisation,contact}],quality_notes:[string]}.",
                "cv": "draft_preview schema: {name,email,phone,location,linkedin,website,summary,skills:[string],languages:[string],experience:[{title,company,location,period,bullets:[string]}],education:[{degree,institution,year,grade}],certifications:[string],projects:[{name,description,tech:[string]}],achievements:[string],interests:[string],referees:[{name,title,organisation,contact}],professional_memberships:[string],volunteering:[string],professional_development:[string],publications:[string],presentations:[string],quality_notes:[string]}.",
                "academic_cv": "draft_preview schema: {name,email,phone,location,linkedin,website,summary,education:[{degree,institution,year,grade}],research:[string],teaching:[string],publications:[string],presentations:[string],grants_awards:[string],professional_memberships:[string],experience:[{title,company,location,period,bullets:[string]}],skills:[string],certifications:[string],languages:[string],projects:[{name,description,tech:[string]}],achievements:[string],interests:[string],referees:[{name,title,organisation,contact}],quality_notes:[string]}.",
                "portfolio": "draft_preview schema: {name,title,bio,contact:{email,github,linkedin},skills:[{name,level}],projects:[{name,description,tech:[string]}],education:[{degree,institution,year}],achievements:[string],quality_notes:[string]}.",
                "cover_letter": "draft_preview schema: {subject,full_letter,quality_notes:[string]}.",
                "org_letter": "draft_preview schema: {subject,full_letter,quality_notes:[string]}."
            }
            system_prompt += "\n\n" + DOCUMENT_GUIDE_PROMPT + "\n\n" + draft_schemas.get(doc_type, draft_schemas["resume"]) + "\nThe draft_preview is a provisional review copy, not a paid final export. Preserve the selected document identity and never fill gaps with invented facts."

        if provider == "gemini":
            from google import genai
            from google.genai import types

            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=45000, retry_options=types.HttpRetryOptions(attempts=1)),
            )
            contents = []
            for item in safe_history:
                contents.append(types.Content(
                    role="user" if item["role"] == "user" else "model",
                    parts=[types.Part.from_text(text=item["content"])],
                ))
            contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message.strip() + context_note)]))
            result = client.models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.6,
                    max_output_tokens=2800 if guided_document_flow else 1200,
                    **({"response_mime_type": "application/json"} if guided_document_flow else {}),
                ),
            )
            answer = (result.text or "").strip()
        else:
            if provider == "grok":
                client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
            elif provider == "groq":
                client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
            else:
                client = OpenAI(api_key=api_key)

            messages = [{"role": "system", "content": system_prompt}]
            messages.extend(safe_history)
            messages.append({"role": "user", "content": message.strip()})
            completion_args = {
                "model": model,
                "messages": messages,
                "max_tokens": 2800 if guided_document_flow else 1200,
                "temperature": 0.6,
            }
            if guided_document_flow:
                completion_args["response_format"] = {"type": "json_object"}
            if provider == "groq" and model.startswith("openai/gpt-oss"):
                completion_args.pop("max_tokens", None)
                completion_args["max_completion_tokens"] = 1200
                completion_args["reasoning_effort"] = "low"
                completion_args["temperature"] = 1
            result = client.chat.completions.create(**completion_args)
            answer = (result.choices[0].message.content or "").strip()

        if not answer:
            return jsonify({"success": False, "error": "I couldn't prepare a useful reply just now. Please try rephrasing your message."}), 502
        if guided_document_flow:
            try:
                guided = json.loads(answer)
                if not isinstance(guided, dict):
                    raise ValueError("Guided response must be an object.")
                message_text = guided.get("message")
                if not isinstance(message_text, str) or not message_text.strip():
                    raise ValueError("Guided response is missing its message.")
                fields = guided.get("fields", [])
                if not isinstance(fields, list):
                    fields = []
                safe_fields = []
                for field in fields[:8]:
                    if not isinstance(field, dict):
                        continue
                    field_id = str(field.get("id") or "").strip()[:40]
                    label = str(field.get("label") or "").strip()[:100]
                    field_type = str(field.get("type") or "text").strip().lower()
                    if not field_id or not label or field_type not in {"text", "textarea", "select", "radio", "checkbox"}:
                        continue
                    choices = field.get("options", [])
                    if not isinstance(choices, list):
                        choices = []
                    safe_fields.append({
                        "id": field_id, "label": label, "type": field_type,
                        "options": [str(value)[:100] for value in choices[:8] if isinstance(value, str) and value.strip()],
                        "placeholder": str(field.get("placeholder") or "")[:160],
                        "required": field.get("required") is True,
                    })
                options = guided.get("options", [])
                if not isinstance(options, list):
                    options = []
                options = [str(option).strip()[:90] for option in options if isinstance(option, str) and option.strip()][:4]
                ready = guided.get("ready_to_generate") is True
                draft_preview = guided.get("draft_preview")
                if ready and not isinstance(draft_preview, dict):
                    ready = False
                    message_text = message_text.strip() + " I'm still shaping the actual document draft, so I'll keep working rather than ask you to approve an empty preview."
                if isinstance(draft_preview, dict):
                    def clean_preview(value, depth=0):
                        if depth > 5:
                            return None
                        if isinstance(value, str):
                            return value[:5000]
                        if isinstance(value, list):
                            return [clean_preview(item, depth + 1) for item in value[:40]]
                        if isinstance(value, dict):
                            return {str(key)[:50]: clean_preview(item, depth + 1) for key, item in list(value.items())[:50]}
                        if isinstance(value, (int, float, bool)) or value is None:
                            return value
                        return None
                    draft_preview = clean_preview(draft_preview)
                    try:
                        if len(json.dumps(draft_preview, ensure_ascii=False).encode("utf-8")) > 60000:
                            draft_preview = None
                    except (TypeError, ValueError):
                        draft_preview = None
                else:
                    draft_preview = None
                draft_token = None
                if isinstance(draft_preview, dict) and current_app.secret_key:
                    from auth_routes import authenticated_user
                    user = authenticated_user()
                    if user is not None:
                        signer = URLSafeTimedSerializer(current_app.secret_key, salt="doccraft-live-draft-v1")
                        draft_token = signer.dumps({"uid": user.id, "doc_type": doc_type, "draft": draft_preview})
                return jsonify({"success": True, "reply": message_text.strip()[:1600], "options": options, "fields": safe_fields, "ready_to_generate": ready, "draft_preview": draft_preview, "draft_token": draft_token, "guided": True})
            except (ValueError, TypeError, json.JSONDecodeError):
                current_app.logger.warning("Guided document assistant returned an invalid structured response.")
                return jsonify({"success": True, "reply": answer[:1600], "options": [], "ready_to_generate": False, "guided": True})
        return jsonify({"success": True, "reply": answer})
    except ValueError as exc:
        current_app.logger.warning("DocCraft Care configuration issue: %s", exc)
        return jsonify({"success": False, "error": "DocCraft Care is not configured for the selected AI provider."}), 503
    except Exception:
        current_app.logger.exception("DocCraft Care request failed")
        return jsonify({"success": False, "error": "DocCraft Care could not reach the AI service. Your message was not charged from your DocCraft wallet. Please try again shortly."}), 502
