"""Login simulado, pregunta y registro de la interacción en Firestore."""
import argparse
import hashlib
import json
import os
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import firestore

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
if not project_id:
    raise RuntimeError("Configura GOOGLE_CLOUD_PROJECT en .env")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--mode", choices=("mock", "openai"), default="mock")
    parser.add_argument("--conversation", help="ID de una conversación existente del mismo usuario")
    args = parser.parse_args()
    email = args.email.strip().lower()
    if not args.name.strip() or "@" not in email or not args.question.strip():
        parser.error("Nombre, email y pregunta deben ser válidos")
    db = firestore.Client(project=project_id, database="rag-lab")
    user_id = hashlib.sha256(email.encode()).hexdigest()
    user = db.collection("users").document(user_id)
    conversation = db.collection("conversations").document(args.conversation) if args.conversation else db.collection("conversations").document()
    if args.conversation:
        existing = conversation.get()
        if not existing.exists or existing.to_dict().get("user_id") != user_id:
            parser.error("La conversación no existe o pertenece a otro usuario")

    if args.mode == "mock":
        answer = random.choice(["Consulta la documentación interna para más información.", "Puedes contactar con el equipo responsable.", "La política se encuentra en el portal interno."])
        model, response_id, usage = "mock", None, None
    else:
        from openai import OpenAI
        if not os.getenv("OPENAI_API_KEY"):
            parser.error("Configura OPENAI_API_KEY en .env para usar OpenAI")
        response = OpenAI().responses.create(model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), input=args.question, max_output_tokens=300, store=False)
        answer, model, response_id = response.output_text, response.model, response.id
        usage = response.usage.model_dump() if response.usage else None

    now = datetime.now(timezone.utc)
    batch = db.batch()
    batch.set(user, {"name": args.name.strip(), "email": email, "last_login_at": now}, merge=True)
    conversation_data = {"user_id": user_id, "last_activity_at": now}
    if not args.conversation:
        conversation_data["created_at"] = now
    batch.set(conversation, conversation_data, merge=True)
    batch.set(conversation.collection("messages").document(), {"role": "user", "content": args.question, "created_at": now})
    batch.set(conversation.collection("messages").document(), {"role": "assistant", "content": answer, "created_at": now + timedelta(microseconds=1), "mode": args.mode, "model": model, "openai_response_id": response_id, "tokens": usage})
    # Un documento por día y modelo; Increment permite sumas concurrentes.
    daily_id = f"{now.date().isoformat()}_{model}"
    counters = {"date": now.date().isoformat(), "model": model, "requests": firestore.Increment(1)}
    for key in ("input_tokens", "output_tokens", "total_tokens"):
        counters[key] = firestore.Increment(usage[key] if usage else 0)
    batch.set(db.collection("usage_daily").document(daily_id), counters, merge=True)
    batch.commit()
    print(json.dumps({"conversation_id": conversation.id, "answer": answer, "mode": args.mode, "model": model, "tokens": usage}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
