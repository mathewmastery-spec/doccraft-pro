from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from auth_routes import authenticated_user
from extensions import db
from models import WorkspaceDraft

workspace_bp = Blueprint("workspace_bp", __name__)


def _valid_workspace_key(value):
    key = str(value or "primary").strip()
    return key if re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key) else ""


@workspace_bp.get("/api/workspace")
def load_workspace():
    user = authenticated_user()
    if user is None:
        return jsonify({"success": False, "error": "Sign in to restore your saved workspace."}), 401
    key = _valid_workspace_key(request.args.get("key"))
    if not key:
        return jsonify({"success": False, "error": "Invalid workspace key."}), 400
    draft = WorkspaceDraft.query.filter_by(user_id=user.id, workspace_key=key).first()
    if draft is None:
        return jsonify({"success": True, "workspace": None})
    return jsonify({"success": True, "workspace": draft.payload})


@workspace_bp.put("/api/workspace")
def save_workspace():
    user = authenticated_user()
    if user is None:
        return jsonify({"success": False, "error": "Sign in to save work across devices."}), 401
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"success": False, "error": "A valid workspace snapshot is required."}), 400
    key = _valid_workspace_key(body.get("key"))
    payload = body.get("workspace")
    if not key or not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Invalid workspace data."}), 400
    try:
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "The workspace contains unsupported data."}), 400
    if len(encoded.encode("utf-8")) > 800_000:
        return jsonify({"success": False, "error": "This workspace is too large to save. Remove large attachments and try again."}), 413
    draft = WorkspaceDraft.query.filter_by(user_id=user.id, workspace_key=key).first()
    client_saved_at = payload.get("savedAt")
    if draft is not None and isinstance(client_saved_at, (int, float)):
        existing_saved_at = draft.payload.get("savedAt", 0) if isinstance(draft.payload, dict) else 0
        if isinstance(existing_saved_at, (int, float)) and client_saved_at < existing_saved_at:
            return jsonify({"success": False, "conflict": True, "error": "A newer saved version already exists. Reload the latest workspace before continuing.", "workspace": draft.payload}), 409
    now = datetime.now(timezone.utc)
    if draft is None:
        draft = WorkspaceDraft(user_id=user.id, workspace_key=key, payload=payload, created_at=now, updated_at=now)
        db.session.add(draft)
    else:
        draft.payload = payload
        draft.updated_at = now
    db.session.commit()
    return jsonify({"success": True, "saved_at": now.isoformat()})


@workspace_bp.delete("/api/workspace")
def delete_workspace():
    user = authenticated_user()
    if user is None:
        return jsonify({"success": False, "error": "Sign in to manage saved work."}), 401
    key = _valid_workspace_key(request.args.get("key"))
    if not key:
        return jsonify({"success": False, "error": "Invalid workspace key."}), 400
    WorkspaceDraft.query.filter_by(user_id=user.id, workspace_key=key).delete()
    db.session.commit()
    return jsonify({"success": True})


@workspace_bp.get("/api/workspaces")
def list_workspaces():
    user = authenticated_user()
    if user is None:
        return jsonify({"success": False, "error": "Sign in to list saved workspaces."}), 401
    drafts = WorkspaceDraft.query.filter_by(user_id=user.id).order_by(WorkspaceDraft.updated_at.desc()).all()
    return jsonify({"success": True, "workspaces": [
        {"key": draft.workspace_key, "label": str((draft.payload or {}).get("label") or draft.workspace_key)[:80],
         "saved_at": (draft.payload or {}).get("savedAt", 0)}
        for draft in drafts
    ]})
