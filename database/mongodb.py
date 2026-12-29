import os
from pathlib import Path
from datetime import datetime, timezone

from pymongo import MongoClient
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DATABASE = os.getenv(
    "MONGODB_DATABASE",
    "shramii_voice_agent"
)

if not MONGODB_URI:
    raise ValueError("MONGODB_URI is missing")

client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=5000
)

db = client[MONGODB_DATABASE]


def initialize_mongodb():

    client.admin.command("ping")

    collections = [
        "call_transcripts",
        "extracted_details",
        "decision_logs"
    ]

    existing = db.list_collection_names()

    for name in collections:

        if name not in existing:
            db.create_collection(name)

        db[name].create_index("visit_id")
        db[name].create_index("customer_id")
        db[name].create_index("created_at")

    db["decision_logs"].create_index("human_handoff")

    print("MongoDB initialized successfully!")

    for name in collections:
        print("Collection:", name)


def save_transcript(data):

    document = {
        **data,
        "created_at": datetime.now(timezone.utc)
    }

    result = db["call_transcripts"].insert_one(document)

    return str(result.inserted_id)


def save_extracted_details(data):

    document = {
        **data,
        "created_at": datetime.now(timezone.utc)
    }

    result = db["extracted_details"].insert_one(document)

    return str(result.inserted_id)


def save_decision(data):

    document = {
        **data,
        "created_at": datetime.now(timezone.utc)
    }

    result = db["decision_logs"].insert_one(document)

    return str(result.inserted_id)


def get_human_handoffs():

    return list(
        db["decision_logs"].find(
            {"human_handoff": True},
            {"_id": 0}
        ).sort("created_at", -1)
    )


if __name__ == "__main__":
    initialize_mongodb()
