from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
import os
from dotenv import load_dotenv

from supabase_service import SupabaseService

load_dotenv()

app = FastAPI(
    title="AI Recruiter API",
    description="Backend API for AI-powered recruitment system",
    version="1.0.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {"message": "AI Recruiter API is running"}


@app.get("/api/resumes")
async def get_all_resumes() -> list[dict]:
    """Get all resumes from the database"""
    try:
        # For now, return empty list since we only have upload functionality
        # In the future, this would fetch from Supabase
        return []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload")
async def upload_resume(
    file: UploadFile = File(...), uploaded_by: str = "anonymous"
) -> Dict[str, Any]:
    """
    Upload a resume file to Supabase storage and save metadata
    Supported formats: PDF, DOC, DOCX
    """
    try:
        # Validate file type
        allowed_types = [
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ]

        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail="File type not supported. Please upload PDF, DOC, or DOCX files.",
            )

        # Validate file size (10MB max)
        max_size = 10 * 1024 * 1024  # 10MB
        file_data = await file.read()

        if len(file_data) > max_size:
            raise HTTPException(status_code=400, detail="File size exceeds 10MB limit")

        # Upload to Supabase
        result = SupabaseService.upload_file(
            file_data=file_data, filename=file.filename, uploaded_by=uploaded_by
        )

        if result["success"]:
            return {
                "message": "File uploaded successfully",
                "resume": result["metadata"],
                "public_url": result["public_url"],
            }
        else:
            raise HTTPException(status_code=500, detail=result["error"])

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload/multiple")
async def upload_multiple_resumes(
    files: List[UploadFile] = File(...), uploaded_by: str = "anonymous"
) -> Dict[str, Any]:
    """
    Upload multiple resume files to Supabase storage and save metadata
    """
    try:
        results = []
        errors = []

        for file in files:
            try:
                # Validate file type
                allowed_types = [
                    "application/pdf",
                    "application/msword",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ]

                if file.content_type not in allowed_types:
                    errors.append(
                        {"filename": file.filename, "error": "File type not supported"}
                    )
                    continue

                # Validate file size (10MB max)
                max_size = 10 * 1024 * 1024  # 10MB
                file_data = await file.read()

                if len(file_data) > max_size:
                    errors.append(
                        {
                            "filename": file.filename,
                            "error": "File size exceeds 10MB limit",
                        }
                    )
                    continue

                # Upload to Supabase
                result = SupabaseService.upload_file(
                    file_data=file_data, filename=file.filename, uploaded_by=uploaded_by
                )

                if result["success"]:
                    results.append(
                        {
                            "filename": file.filename,
                            "resume": result["metadata"],
                            "public_url": result["public_url"],
                        }
                    )
                else:
                    errors.append({"filename": file.filename, "error": result["error"]})

            except Exception as e:
                errors.append({"filename": file.filename, "error": str(e)})

        return {
            "message": f"Processed {len(files)} files",
            "uploaded": len(results),
            "failed": len(errors),
            "results": results,
            "errors": errors,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
