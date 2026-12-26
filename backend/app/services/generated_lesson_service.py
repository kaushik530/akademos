from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pydantic import ValidationError

from app.content.graph import load_graph
from app.content.lessons import (
    GuidedActivitySection, LessonRecord, load_lessons,
)
from app.content.questions import load_questions

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
GENERATED_DIR = Path(os.getenv("GENERATED_LESSONS_DIR", str(BACKEND_DIR / "data" / "generated_lessons")))


class LessonGenerationUnavailable(RuntimeError):
    pass


class LessonGenerationFailed(RuntimeError):
    pass


def _references_for(kc_id: str) -> list[dict]:
    authored = next((lesson for lesson in load_lessons() if lesson.kc_id == kc_id), None)
    return [item.model_dump(mode="json") for item in authored.references] if authored else []


def _activities_for(kc_id: str) -> list[dict]:
    authored = next((lesson for lesson in load_lessons() if lesson.kc_id == kc_id), None)
    if not authored:
        return []
    return [section.model_dump(mode="json") for section in authored.sections if isinstance(section, GuidedActivitySection)]


def _learner_cache_key(user_id: int) -> str:
    # A keyed digest prevents easy enumeration of small sequential account IDs.
    from app.config import settings

    return hmac.new(
        settings.jwt_secret_key.encode("utf-8"), str(user_id).encode("ascii"), hashlib.sha256
    ).hexdigest()[:24]


def _learner_cache_directory(user_id: int) -> Path:
    return GENERATED_DIR / "learners" / _learner_cache_key(user_id)


def _cache_path(kc_id: str, user_id: int) -> Path:
    return _learner_cache_directory(user_id) / f"{kc_id.lower()}.json"


def _read_cached_lesson(kc_id: str, user_id: int) -> tuple[LessonRecord | None, str | None]:
    path = _cache_path(kc_id, user_id)
    if not path.exists():
        return None, None
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(envelope, dict) or not isinstance(envelope.get("lesson"), dict):
            raise ValueError("Invalid learner lesson cache envelope")
        lesson = LessonRecord.model_validate(envelope["lesson"])
        if lesson.kc_id != kc_id or lesson.content_origin != "ai_generated":
            raise LessonGenerationFailed("Cached generated lesson failed its identity check.")
        fingerprint = envelope.get("context_fingerprint")
        if not isinstance(fingerprint, str) or len(fingerprint) != 64:
            raise ValueError("Invalid personalization fingerprint")
        question_by_id = {question.id: question for question in load_questions()}
        for section in lesson.sections:
            if isinstance(section, GuidedActivitySection):
                for question_id in section.question_ids:
                    question = question_by_id.get(question_id)
                    if question is None or question.kc != kc_id or question.kind != section.purpose:
                        raise LessonGenerationFailed("Cached lesson references an unavailable activity question.")
        return lesson, fingerprint
    except (OSError, ValueError, ValidationError, json.JSONDecodeError) as exc:
        raise LessonGenerationFailed("Cached generated lesson is invalid. Regenerate it after reviewing the cache file.") from exc


def load_generated_lesson(kc_id: str, user_id: int) -> LessonRecord | None:
    lesson, _ = _read_cached_lesson(kc_id, user_id)
    return lesson


def _context_fingerprint(learner_context: dict) -> str:
    serialized = json.dumps(learner_context, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _lesson_schema() -> dict:
    # Keep the provider schema intentionally simple; Pydantic performs the authoritative validation.
    return {
        "type": "object", "additionalProperties": False,
        "properties": {
            "title": {"type": "string"},
            "summary": {"type": "string"},
            "learning_objectives": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 5},
            "estimated_minutes": {"type": "integer", "minimum": 8, "maximum": 45},
            "sections": {"type": "array", "minItems": 4, "maxItems": 8, "items": {
                "anyOf": [
                    {"type": "object", "additionalProperties": False, "properties": {"type":{"const":"explanation"},"id":{"type":"string"},"heading":{"type":"string"},"paragraphs":{"type":"array","items":{"type":"string"},"minItems":2},"key_points":{"type":"array","items":{"type":"string"}}},"required":["type","id","heading","paragraphs","key_points"]},
                    {"type": "object", "additionalProperties": False, "properties": {"type":{"const":"worked_example"},"id":{"type":"string"},"heading":{"type":"string"},"scenario":{"type":"string"},"steps":{"type":"array","items":{"type":"object","additionalProperties":False,"properties":{"title":{"type":"string"},"explanation":{"type":"string"},"code":{"type":["string","null"]}},"required":["title","explanation","code"]},"minItems":2},"takeaway":{"type":"string"}},"required":["type","id","heading","scenario","steps","takeaway"]},
                    {"type": "object", "additionalProperties": False, "properties": {"type":{"const":"misconception"},"id":{"type":"string"},"heading":{"type":"string"},"misconception":{"type":"string"},"correction":{"type":"string"},"why_it_matters":{"type":"string"}},"required":["type","id","heading","misconception","correction","why_it_matters"]},
                    {"type": "object", "additionalProperties": False, "properties": {"type":{"const":"callout"},"id":{"type":"string"},"heading":{"type":"string"},"tone":{"type":"string","enum":["note","tip","warning"]},"body":{"type":"string"}},"required":["type","id","heading","tone","body"]},
                    {"type": "object", "additionalProperties": False, "properties": {"type":{"const":"visualization_brief"},"id":{"type":"string"},"heading":{"type":"string"},"visualization":{"type":"string","enum":["array_trace","recursion_tree","dp_table","graph_walkthrough","complexity_comparison"]},"purpose":{"type":"string"},"steps":{"type":"array","items":{"type":"object","additionalProperties":False,"properties":{"title":{"type":"string"},"explanation":{"type":"string"},"focus":{"type":"array","items":{"type":"string"}}},"required":["title","explanation","focus"]},"minItems":2}},"required":["type","id","heading","visualization","purpose","steps"]}
                ]
            }}
        },
        "required": ["title", "summary", "learning_objectives", "estimated_minutes", "sections"]
    }


def _provider_prompt(kc_context: dict) -> tuple[str, str]:
    system_prompt = (
        "You are an expert DSA instructor writing a precise, beginner-accessible lesson. "
        "Return only the requested JSON. Never invent prerequisite edges, citations, "
        "question IDs, answer keys, mastery claims or peer-review claims. Explain assumptions. "
        "Use learner context only to adapt pacing, scaffolding, example complexity and recap depth. "
        "Never state that a learner has a confirmed weakness or mastery based only on labels. "
        "Use small concrete examples, trace every important step, and distinguish worst-case "
        "from average-case complexity when relevant. Do not copy source text. "
        "Write for an intelligent learner. Do not explain obvious interface conventions, "
        "repeat the heading in the first sentence, or add labels that merely restate nearby content. "
        "Prefer direct statements, concrete reasoning and varied sentence lengths. Remove stock "
        "openers, motivational filler, inflated claims, rhetorical questions and generic conclusions. "
        "Avoid the common AI-marketing vocabulary and phrases supplied in the Akademos writing standard. "
        "Do not add prose whose only purpose is to announce what the next paragraph will explain. "
        "Use headings only when they help the learner locate a distinct idea or step. "
        "The output object MUST use exactly these top-level keys: title, summary, "
        "learning_objectives, estimated_minutes, sections. Do not wrap the object in lesson_plan "
        "or any other envelope. Each section MUST be one of these exact shapes: "
        "explanation={type,id,heading,paragraphs,key_points}; "
        "worked_example={type,id,heading,scenario,steps,takeaway} where each step={title,explanation,code}; "
        "misconception={type,id,heading,misconception,correction,why_it_matters}; "
        "callout={type,id,heading,tone,body} where tone is note, tip or warning; "
        "visualization_brief={type,id,heading,visualization,purpose,steps} where each step={title,explanation,focus}. "
        "Use section type values exactly as written. IDs must be lowercase kebab-case. "
        "Do not add fields, omit required fields, or invent guided activities. "
        "For visualization_brief, visualization MUST be exactly one of array_trace, recursion_tree, dp_table, graph_walkthrough, complexity_comparison; "
        "every focus value MUST be an array of strings. Do not put descriptive prose in enum fields. "
        "Each section MUST be a flat object with a top-level type key; never wrap it in an object named after the section type."
    )
    user_prompt = (
        "Create a complete teaching lesson for this canonical Akademos knowledge component. "
        "Respect the supplied prerequisites and objective. Explain prerequisite concepts only "
        "as needed; do not redefine the graph. Include at least one worked example, one common "
        "misconception with correction, a useful caution/tip, and a meaningful visualization "
        "brief. Do not include guided_activity sections; Akademos attaches its existing vetted "
        "question-bank activities separately. Use the provided reference list only and do not "
        "invent citations. Avoid answer keys. Fit the lesson into the learner's available study time "
        "when possible. If evidence is absent or inconclusive, teach from a clear beginner-friendly baseline. "
        "Treat misconception signals as tentative instructional hints, not diagnoses. "
        "Keep the lesson concise and information-dense: exactly five generated sections, "
        "one each of explanation, worked_example, misconception, callout and visualization_brief. "
        "Use 2 short explanation paragraphs, 3 key points, 2-3 worked steps, and 2 visualization steps. "
        "Avoid repetition, long introductions and conclusions.\n\nCONTEXT:\n" + json.dumps(kc_context, ensure_ascii=False)
    )
    return system_prompt, user_prompt


def _gemini_schema(schema: dict) -> dict:
    """Translate the provider-neutral schema into Gemini's supported JSON Schema subset."""
    if isinstance(schema, list):
        return [_gemini_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    converted = {}
    for key, value in schema.items():
        if key == "const":
            converted["enum"] = [value]
        elif key == "additionalProperties":
            # Gemini structured output uses a supported subset; Pydantic remains authoritative.
            continue
        elif key == "type" and isinstance(value, list) and "null" in value:
            non_null = [item for item in value if item != "null"]
            converted["type"] = non_null[0] if len(non_null) == 1 else non_null
            converted["nullable"] = True
        else:
            converted[key] = _gemini_schema(value)
    return converted


def _request_gemini(kc_context: dict) -> dict:
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model = (os.getenv("GEMINI_MODEL") or "gemini-3.8-flash").strip()
    provider = (os.getenv("LLM_PROVIDER") or "none").strip().lower()
    if provider != "gemini" or not api_key or not model:
        raise LessonGenerationUnavailable(
            "Gemini lesson generation is not configured. Set LLM_PROVIDER=gemini, "
            "GEMINI_API_KEY and GEMINI_MODEL in backend/.env, then restart the backend."
        )

    system_prompt, user_prompt = _provider_prompt(kc_context)
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseJsonSchema": _gemini_schema(_lesson_schema()),
            "temperature": 0.25,
            "maxOutputTokens": 6500,
        },
    }
    from urllib.parse import quote
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model, safe='')}:generateContent",
        data=json.dumps(body).encode("utf-8"),
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=75) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Do not surface provider response bodies: they may echo request content or metadata.
        raise LessonGenerationFailed(f"Gemini returned HTTP {exc.code}. Check the model, API key permissions and AI Studio usage limits.") from exc
    except json.JSONDecodeError as exc:
        raise LessonGenerationFailed("Gemini returned an invalid API response. Try again later.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise LessonGenerationFailed("Could not reach Gemini. Check your connection and try again.") from exc
    try:
        candidates = payload["candidates"]
        if not candidates:
            raise ValueError("no candidates")
        candidate = candidates[0]
        finish_reason = candidate.get("finishReason")
        if finish_reason not in (None, "STOP"):
            raise ValueError(f"generation ended with {finish_reason}")
        parts = candidate["content"]["parts"]
        content = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
        result = json.loads(content)
    except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise LessonGenerationFailed("Gemini returned an empty, blocked, truncated or invalid structured lesson.") from exc
    if not isinstance(result, dict):
        raise LessonGenerationFailed("Gemini returned a lesson in an unexpected format.")
    return result



def _normalize_freeai_lesson(payload: dict, kc_context: dict | None = None) -> dict:
    """Normalize common provider formatting quirks without relaxing lesson validation."""
    sections = payload.get("sections")
    if not isinstance(sections, list):
        return payload

    section_types = {
        "explanation", "worked_example", "misconception", "callout",
        "guided_activity", "visualization_brief",
    }
    normalized = []
    for section in sections:
        if isinstance(section, dict) and len(section) == 1:
            wrapper_type, wrapped = next(iter(section.items()))
            if wrapper_type in section_types and isinstance(wrapped, dict):
                section = dict(wrapped)
                section.setdefault("type", wrapper_type)
        # Routed models sometimes emit richer worked-example detail. Preserve
        # it in the canonical explanation field without relaxing strict validation.
        if isinstance(section, dict) and section.get("type") == "worked_example":
            steps = section.get("steps")
            if isinstance(steps, list):
                for step in steps:
                    if not isinstance(step, dict) or "steps_detail" not in step:
                        continue
                    detail = step.pop("steps_detail")
                    if isinstance(detail, list):
                        detail_text = "\n".join(
                            str(item).strip() for item in detail if str(item).strip()
                        )
                    elif isinstance(detail, str):
                        detail_text = detail.strip()
                    else:
                        detail_text = ""
                    existing = step.get("explanation")
                    if detail_text:
                        if isinstance(existing, str) and existing.strip():
                            step["explanation"] = f"{existing.strip()}\n\n{detail_text}"
                        else:
                            step["explanation"] = detail_text
        normalized.append(section)
    kc_id = ((kc_context or {}).get("kc") or {}).get("id")
    visualization_by_kc = {
        "ARR": "array_trace", "STKQ": "array_trace", "HEAP": "array_trace",
        "TREE": "recursion_tree", "REC": "recursion_tree", "MEMO": "dp_table",
        "DP": "dp_table", "GRAPH": "graph_walkthrough", "DIJK": "graph_walkthrough",
        "BIGO": "complexity_comparison",
    }
    for section in normalized:
        if not isinstance(section, dict) or section.get("type") != "visualization_brief":
            continue
        if section.get("visualization") not in {
            "array_trace", "recursion_tree", "dp_table", "graph_walkthrough", "complexity_comparison"
        }:
            section["visualization"] = visualization_by_kc.get(kc_id, "array_trace")
        steps = section.get("steps")
        if isinstance(steps, list):
            for step in steps:
                if isinstance(step, dict) and isinstance(step.get("focus"), str):
                    step["focus"] = [step["focus"]]
    result = dict(payload)
    result["sections"] = normalized
    return result


def _request_freeai(kc_context: dict, *, model_override: str | None = None) -> dict:
    api_key = (os.getenv("FREEAI_API_KEY") or "").strip()
    model = (model_override or os.getenv("FREEAI_MODEL") or "cheaperinference/beam-contributor").strip()
    provider = (os.getenv("LLM_PROVIDER") or "none").strip().lower()
    if provider != "freeai" or not api_key or not model:
        raise LessonGenerationUnavailable(
            "FreeAI lesson generation is not configured. Set LLM_PROVIDER=freeai, "
            "FREEAI_API_KEY and FREEAI_MODEL in backend/.env, then restart the backend."
        )

    system_prompt, user_prompt = _provider_prompt(kc_context)
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt + " Return one valid JSON object only."},
            {"role": "user", "content": user_prompt},
        ],
        # The routed Nemotron model spent the entire completion budget on hidden reasoning.
        # Disable reasoning explicitly so the token budget is available for lesson content.
        "reasoning": {"enabled": False},
        # Keep lessons focused: the app adds vetted activities separately.
        # A smaller completion budget reduces latency and avoids rambling output.
        "temperature": 0.15,
        "max_tokens": 2600,
        # FreeAI's Auto routes can select different upstream models. JSON mode is
        # more broadly compatible than strict JSON Schema across those changing routes;
        # Akademos' strict Pydantic model remains the authoritative schema validator.
        "response_format": {"type": "json_object"},
    }
    request = Request(
        "https://www.freeai.com/api/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    request_started = time.monotonic()
    try:
        with urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Prefer the fast direct model, but fall back to FreeAI's managed chat route
        # when that model is temporarily unavailable or rate-limited.
        fallback_model = "auto/chat:free"
        if model != fallback_model and exc.code in (404, 429, 502, 503):
            logger.warning("FreeAI model unavailable model=%s status=%d; retrying with fallback=%s", model, exc.code, fallback_model)
            return _request_freeai(kc_context, model_override=fallback_model)
        # Avoid exposing provider response bodies or credentials in learner-facing errors.
        status_messages = {
            401: "FreeAI rejected the API token. Check FREEAI_API_KEY in backend/.env.",
            403: "FreeAI denied access to the selected model. Check model availability and token permissions.",
            404: "FreeAI endpoint or model was not found. Check the configured base URL and model ID.",
            429: "FreeAI rate-limited the request. Wait before trying again.",
            502: "FreeAI's upstream model provider failed. Try again shortly.",
            503: "FreeAI has no available capacity for this request. Try again shortly.",
        }
        message = status_messages.get(exc.code, f"FreeAI returned HTTP {exc.code}. Check its service status and configuration.")
        raise LessonGenerationFailed(message) from exc
    except json.JSONDecodeError as exc:
        raise LessonGenerationFailed("FreeAI returned an invalid API response. Try again later.") from exc
    except TimeoutError as exc:
        raise LessonGenerationFailed("FreeAI took too long to generate this lesson. No lesson was saved; retry in a moment.") from exc
    except URLError as exc:
        raise LessonGenerationFailed("Could not connect to FreeAI. Check your internet connection and retry.") from exc
    except OSError as exc:
        raise LessonGenerationFailed("A network error interrupted the FreeAI request. Retry in a moment.") from exc

    try:
        choices = payload["choices"]
        if not choices:
            raise ValueError("no choices")
        choice = choices[0]
        finish_reason = choice.get("finish_reason")
        if finish_reason not in (None, "stop"):
            if finish_reason == "length":
                raise LessonGenerationFailed("FreeAI reached its output limit before completing the lesson. Try again.")
            raise ValueError("incomplete response")
        content = choice["message"]["content"]
        if isinstance(content, list):
            content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
        if not isinstance(content, str) or not content.strip():
            raise ValueError("empty message content")
        result = json.loads(content)
    except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise LessonGenerationFailed("FreeAI returned an empty or invalid JSON lesson. No lesson was saved; retry once.") from exc
    if not isinstance(result, dict):
        raise LessonGenerationFailed("FreeAI returned a lesson in an unexpected format.")
    logger.info(
        "FreeAI completion received model=%s elapsed_seconds=%.2f finish_reason=%s usage=%s",
        payload.get("model", "unknown"), time.monotonic() - request_started,
        choice.get("finish_reason", "unknown"), payload.get("usage", {}),
    )
    return _normalize_freeai_lesson(result, kc_context)


def _request_provider(kc_context: dict) -> dict:
    provider = (os.getenv("LLM_PROVIDER") or "none").strip().lower()
    if provider == "freeai":
        return _request_freeai(kc_context)
    if provider == "gemini":
        return _request_gemini(kc_context)
    raise LessonGenerationUnavailable(
        "AI lesson generation is disabled. Set LLM_PROVIDER=freeai and configure FREEAI_API_KEY in backend/.env."
    )


def generate_lesson(
    kc_id: str,
    user_id: int,
    learner_context: dict,
    *,
    force_regenerate: bool = False,
) -> LessonRecord:
    graph = load_graph()
    kc = graph.get_kc(kc_id)
    if kc is None:
        raise LessonGenerationFailed(f"Unknown knowledge component: {kc_id}.")
    fingerprint = _context_fingerprint(learner_context)
    existing, existing_fingerprint = _read_cached_lesson(kc_id, user_id)
    if existing is not None and existing_fingerprint == fingerprint and not force_regenerate:
        return existing

    cache_dir = _learner_cache_directory(user_id)
    cache_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(cache_dir, 0o700)
    lock_path = cache_dir / f"{kc_id.lower()}.lock"
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        try:
            if time.time() - lock_path.stat().st_mtime > 180:
                lock_path.unlink()
                lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            else:
                raise LessonGenerationFailed("A personalized lesson for this concept is already being generated. Wait briefly and retry.")
        except FileNotFoundError:
            raise LessonGenerationFailed("A personalized lesson for this concept is already being generated. Wait briefly and retry.")
        except FileExistsError as exc:
            raise LessonGenerationFailed("A personalized lesson for this concept is already being generated. Wait briefly and retry.") from exc
    try:
        os.write(lock_fd, str(os.getpid()).encode("ascii"))
        os.close(lock_fd)
        existing, existing_fingerprint = _read_cached_lesson(kc_id, user_id)
        if existing is not None and existing_fingerprint == fingerprint and not force_regenerate:
            return existing
        return _generate_and_cache_lesson(kc_id, graph, user_id, learner_context, fingerprint)
    finally:
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


def _generate_and_cache_lesson(
    kc_id: str,
    graph,
    user_id: int,
    learner_context: dict,
    fingerprint: str,
) -> LessonRecord:
    kc = graph.get_kc(kc_id)
    prerequisites = []
    for edge in graph.edges:
        if edge.to_kc == kc_id:
            prerequisite = graph.get_kc(edge.from_kc)
            if prerequisite:
                prerequisites.append({"id": prerequisite.id, "name": prerequisite.name, "objective": prerequisite.objective, "relationship": edge.type, "rationale": edge.rationale})
    references = _references_for(kc_id)
    activities = _activities_for(kc_id)
    context = {
        "kc": {"id": kc.id, "name": kc.name, "area": kc.area, "objective": kc.objective, "estimated_minutes": kc.minutes, "cross_cutting": kc.cross_cutting},
        "prerequisites": prerequisites,
        "canonical_graph_rule": "Only the supplied prerequisites are canonical. Helpful prerequisites are marked relationship=soft.",
        "reference_sources": references,
        "learner_context": learner_context,
    }
    generated = _request_provider(context)
    generated_sections = generated.get("sections")
    if not isinstance(generated_sections, list):
        raise LessonGenerationFailed("The model response did not contain lesson sections.")
    for activity in activities:
        generated_sections.append(activity)
    learner_key = _learner_cache_key(user_id)[:8]
    raw = {
        "schema_version":"1.0", "id":f"ai-lesson-{kc_id.lower()}-{learner_key}-{fingerprint[:12]}", "kc_id":kc_id,
        "title":generated.get("title"), "summary":generated.get("summary"),
        "learning_objectives":generated.get("learning_objectives"),
        "estimated_minutes":generated.get("estimated_minutes"), "sections":generated_sections,
        "references":references, "author":"Akademos AI content service",
        "review_status":"ai_generated", "reviewed_by":None, "publication_status":"draft",
        "content_origin":"ai_generated",
    }
    try:
        lesson = LessonRecord.model_validate(raw)
        question_by_id = {question.id: question for question in load_questions(graph=graph)}
        for section in lesson.sections:
            if isinstance(section, GuidedActivitySection):
                for question_id in section.question_ids:
                    question = question_by_id.get(question_id)
                    if question is None or question.kc != kc_id or question.kind != section.purpose:
                        raise LessonGenerationFailed("The lesson's existing activity links no longer match the question bank.")
    except ValidationError as exc:
        # Log locations and error types, never generated inputs or learner data.
        issues = [
            {"location": list(error.get("loc", ())), "type": error.get("type"), "message": error.get("msg")}
            for error in exc.errors(include_input=False, include_url=False)
        ]
        logger.warning(
            "Generated lesson failed schema validation kc_id=%s issue_count=%d issues=%s",
            kc_id, len(issues), issues,
        )
        raise LessonGenerationFailed("The generated lesson did not match Akademos' required lesson structure. No lesson was saved; retry generation.") from exc

    target = _cache_path(kc_id, user_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    envelope = {"context_fingerprint": fingerprint, "lesson": json.loads(lesson.model_dump_json())}
    fd, temp_name = tempfile.mkstemp(prefix=f"{kc_id.lower()}-", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(envelope, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    return lesson
