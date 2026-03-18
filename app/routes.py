from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from typing import List, Optional
import uuid
import base64

from app.rekognition_service import RekognitionService
from app.schemas import InputImageResponse, SearchResponse
from app.config import settings

router = APIRouter(prefix="/faces", tags=["Face Search"])
rekognition = RekognitionService()

# Session-এ indexed face গুলো রাখবো (production-এ Redis ব্যবহার করো)
_indexed_faces: dict = {}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT 1: Input Images নেওয়া
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
@router.post(
    "/input",
    response_model=InputImageResponse,
    summary="Step 1: যাকে খুঁজবে তার 1-3 টা ছবি দাও",
    description="""
    এই endpoint-এ তুমি **1 থেকে 3টা ছবি** দেবে যে person-কে gallery তে খুঁজতে চাও।
    
    - প্রতিটা ছবিতে clearly face দেখা যেতে হবে
    - সর্বোচ্চ ৫ MB প্রতি ছবি
    - Supported: JPG, PNG, WEBP
    
    Return করবে একটা **session_id** — এটা দিয়ে Step 2 (search) করবে।
    """
)
async def input_images(
    images: List[UploadFile] = File(..., description="1-3টা ছবি upload করো"),
):
    # Validation
    if len(images) < 1 or len(images) > settings.MAX_INPUT_IMAGES:
        raise HTTPException(
            status_code=400,
            detail=f"১ থেকে {settings.MAX_INPUT_IMAGES}টা ছবি দিতে হবে"
        )

    session_id = str(uuid.uuid4())
    indexed = []
    errors = []

    for i, image in enumerate(images):
        # File size check
        content = await image.read()
        size_mb = len(content) / (1024 * 1024)
        if size_mb > settings.MAX_FILE_SIZE_MB:
            errors.append(f"ছবি {i+1}: সাইজ {size_mb:.1f}MB — সর্বোচ্চ {settings.MAX_FILE_SIZE_MB}MB হতে হবে")
            continue

        # Format check
        if image.content_type not in ["image/jpeg", "image/png", "image/webp"]:
            errors.append(f"ছবি {i+1}: শুধু JPG, PNG, WEBP চলবে")
            continue

        try:
            image_id = f"{session_id}_input_{i}"
            result = rekognition.index_face(content, image_id)
            indexed.append({
                "image_index": i + 1,
                "filename": image.filename,
                **result
            })
        except ValueError as e:
            errors.append(f"ছবি {i+1} ({image.filename}): {str(e)}")
        except Exception as e:
            errors.append(f"ছবি {i+1}: AWS error — {str(e)}")

    if not indexed:
        raise HTTPException(
            status_code=422,
            detail={"message": "কোনো ছবি থেকেই face detect করা যায়নি", "errors": errors}
        )

    # Session-এ save করো
    _indexed_faces[session_id] = {
        "face_ids": [f["face_id"] for f in indexed],
        "image_ids": [f["image_id"] for f in indexed],
    }

    return InputImageResponse(
        session_id=session_id,
        message=f"সফলভাবে {len(indexed)}টা face index করা হয়েছে। এখন /search দিয়ে gallery scan করো।",
        indexed_faces=indexed,
        errors=errors if errors else None
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ENDPOINT 2: Gallery Search করা
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
@router.post(
    "/search",
    response_model=SearchResponse,
    summary="Step 2: Gallery তে same person খোঁজো",
    description="""
    Step 1 থেকে পাওয়া **session_id** ও gallery-র ছবিগুলো দাও।
    
    AI প্রতিটা gallery ছবি scan করে দেখবে input person আছে কিনা।
    
    Return করবে matched ছবিগুলো similarity score সহ (বেশি score = বেশি মিল)।
    """
)
async def search_gallery(
    session_id: str = Form(..., description="Step 1 থেকে পাওয়া session_id"),
    gallery_images: List[UploadFile] = File(..., description="Gallery-র ছবিগুলো"),
    threshold: Optional[float] = Form(
        default=80.0,
        description="Similarity threshold % (default 80 — কমালে বেশি result কিন্তু কম accurate)",
        ge=50.0,
        le=99.9
    ),
):
    # Session check
    if session_id not in _indexed_faces:
        raise HTTPException(
            status_code=404,
            detail="session_id পাওয়া যায়নি। আগে /input endpoint-এ ছবি দিন।"
        )

    if len(gallery_images) > settings.MAX_GALLERY_IMAGES:
        raise HTTPException(
            status_code=400,
            detail=f"একবারে সর্বোচ্চ {settings.MAX_GALLERY_IMAGES}টা gallery ছবি দেওয়া যাবে"
        )

    session_data = _indexed_faces[session_id]

    # Gallery images প্রস্তুত করো
    gallery = []
    skipped = []
    for i, img in enumerate(gallery_images):
        content = await img.read()
        size_mb = len(content) / (1024 * 1024)
        if size_mb > settings.MAX_FILE_SIZE_MB:
            skipped.append(img.filename)
            continue
        gallery.append({
            "id": img.filename or f"gallery_{i}",
            "bytes": content
        })

    # AWS Rekognition দিয়ে search করো
    try:
        matches = rekognition.search_faces_in_gallery(
            gallery_images=gallery,
            face_ids=session_data["image_ids"],
            threshold=threshold,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")
    finally:
        # Search শেষে face গুলো collection থেকে মুছে দাও (privacy)
        rekognition.delete_faces(session_data["face_ids"])
        del _indexed_faces[session_id]

    return SearchResponse(
        session_id=session_id,
        total_gallery_scanned=len(gallery),
        total_matches=len(matches),
        similarity_threshold=threshold,
        matches=matches,
        skipped_files=skipped if skipped else None,
        message=f"{len(gallery)}টা ছবি scan করে {len(matches)}টা match পাওয়া গেছে"
    )


@router.delete(
    "/session/{session_id}",
    summary="Session মুছে ফেলো (optional cleanup)"
)
async def clear_session(session_id: str):
    if session_id in _indexed_faces:
        rekognition.delete_faces(_indexed_faces[session_id]["face_ids"])
        del _indexed_faces[session_id]
    return {"message": "Session clear করা হয়েছে"}
