import os
import uuid
from typing import Dict, Any
from dotenv import load_dotenv
from supabase.client import create_client
from datetime import datetime

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
BUCKET_NAME = os.getenv("BUCKET_NAME", "resumes")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Supabase credentials not found in .env")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


class SupabaseService:
    @staticmethod
    def upload_file(
        file_data: bytes, filename: str, uploaded_by: str
    ) -> Dict[str, Any]:
        """
        Upload file to Supabase storage and save metadata to database
        Returns: Dict containing success status, metadata, and public_url
        """
        storage_path = f"{uuid.uuid4()}_{filename}"

        # Upload to Storage
        supabase.storage.from_(BUCKET_NAME).upload(
            storage_path,
            file_data,
        )

        # Generate a UUID for uploaded_by if it's "anonymous"
        if uploaded_by == "anonymous":
            uploaded_by_uuid = str(uuid.uuid4())
        else:
            # Try to parse as UUID, if fails generate a new one
            try:
                uuid.UUID(uploaded_by)
                uploaded_by_uuid = uploaded_by
            except (ValueError, AttributeError):
                uploaded_by_uuid = str(uuid.uuid4())

        # Insert metadata into table
        metadata = {
            "filename": filename,
            "storage_path": storage_path,
            "uploaded_by": uploaded_by_uuid,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }

        response = supabase.table("resumes_metadata").insert(metadata).execute()

        # Get public URL (if bucket is public)
        public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(storage_path)

        return {
            "success": True,
            "metadata": response.data[0],
            "public_url": public_url,
            "storage_path": storage_path,
        }
