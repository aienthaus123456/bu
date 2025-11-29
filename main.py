"""
AI Product Scanner - Main Application

A smart product identification system for retail shops that uses
AI-powered image recognition instead of barcodes.
"""
import os
import uuid
import shutil
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import database as db
from ai_service import identify_product, extract_embedding, preprocess_image
from config import IMAGES_DIR, SIMILARITY_THRESHOLD, TOP_K_RESULTS

# Initialize FastAPI app
app = FastAPI(
    title="AI Product Scanner",
    description="AI-powered product identification for retail POS systems",
    version="1.0.0"
)

# CORS middleware for API access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates and static files
templates_dir = Path(__file__).parent / "templates"
static_dir = Path(__file__).parent / "static"
templates_dir.mkdir(exist_ok=True)
static_dir.mkdir(exist_ok=True)

templates = Jinja2Templates(directory=str(templates_dir))
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")


# Pydantic models for API
class ProductCreate(BaseModel):
    name: str
    sku: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    description: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    sku: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    description: Optional[str] = None


class ScanResult(BaseModel):
    success: bool
    matches: list
    message: str


# ==================== Web UI Routes ====================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page with scanner interface."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/products", response_class=HTMLResponse)
async def products_page(request: Request):
    """Product management page."""
    products = db.get_all_products()
    return templates.TemplateResponse("products.html", {
        "request": request,
        "products": products
    })


@app.get("/history", response_class=HTMLResponse)
async def history_page(request: Request):
    """Scan history page."""
    history = db.get_scan_history(limit=100)
    return templates.TemplateResponse("history.html", {
        "request": request,
        "history": history
    })


# ==================== API Routes ====================

@app.post("/api/scan", response_model=ScanResult)
async def scan_product(image: UploadFile = File(...)):
    """
    Scan an image to identify the product.

    This is the main endpoint for your POS integration.
    Upload a product image and get back matching products.
    """
    try:
        # Read image data
        image_data = await image.read()

        if not image_data:
            raise HTTPException(status_code=400, detail="No image data received")

        # Get all product embeddings from database
        product_embeddings = db.get_all_embeddings()

        if not product_embeddings:
            return ScanResult(
                success=False,
                matches=[],
                message="No products registered yet. Please add products first."
            )

        # Identify product
        matches, _ = identify_product(
            image_data,
            product_embeddings,
            top_k=TOP_K_RESULTS,
            threshold=SIMILARITY_THRESHOLD
        )

        if matches:
            # Log scan to history
            best_match = matches[0]
            db.add_scan_history(
                product_id=best_match['product_id'],
                confidence=best_match['confidence'] / 100
            )

            return ScanResult(
                success=True,
                matches=matches,
                message=f"Found {len(matches)} matching product(s)"
            )
        else:
            return ScanResult(
                success=False,
                matches=[],
                message="No matching products found. Try adding this product first."
            )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/products")
async def create_product(product: ProductCreate):
    """Create a new product."""
    try:
        product_id = db.add_product(
            name=product.name,
            sku=product.sku,
            price=product.price,
            category=product.category,
            description=product.description
        )
        return {"success": True, "product_id": product_id, "message": "Product created"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/products")
async def list_products(search: Optional[str] = None):
    """List all products or search by query."""
    if search:
        products = db.search_products(search)
    else:
        products = db.get_all_products()
    return {"products": products}


@app.get("/api/products/{product_id}")
async def get_product(product_id: int):
    """Get a single product by ID."""
    product = db.get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Get product images
    images = db.get_product_images(product_id)
    product['images'] = images

    return product


@app.put("/api/products/{product_id}")
async def update_product(product_id: int, product: ProductUpdate):
    """Update a product."""
    update_data = product.dict(exclude_unset=True)
    success = db.update_product(product_id, **update_data)

    if not success:
        raise HTTPException(status_code=404, detail="Product not found")

    return {"success": True, "message": "Product updated"}


@app.delete("/api/products/{product_id}")
async def delete_product(product_id: int):
    """Delete a product and all its images."""
    # Get product images to delete files
    images = db.get_product_images(product_id)

    # Delete from database
    success = db.delete_product(product_id)

    if not success:
        raise HTTPException(status_code=404, detail="Product not found")

    # Delete image files
    for img in images:
        try:
            image_path = IMAGES_DIR / img['image_path']
            if image_path.exists():
                image_path.unlink()
        except Exception:
            pass

    return {"success": True, "message": "Product deleted"}


@app.post("/api/products/{product_id}/images")
async def add_product_image(
    product_id: int,
    image: UploadFile = File(...)
):
    """
    Add a training image for a product.

    Upload multiple images of the same product from different angles
    to improve recognition accuracy.
    """
    # Verify product exists
    product = db.get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    try:
        # Read and process image
        image_data = await image.read()
        processed_image = preprocess_image(image_data)

        # Extract embedding
        embedding = extract_embedding(processed_image)

        # Save image file
        file_extension = image.filename.split('.')[-1] if '.' in image.filename else 'jpg'
        filename = f"{product_id}_{uuid.uuid4().hex[:8]}.{file_extension}"
        image_path = IMAGES_DIR / filename

        # Save processed image
        processed_image.save(str(image_path), quality=90)

        # Save to database
        image_id = db.add_product_image(
            product_id=product_id,
            image_path=filename,
            embedding=embedding
        )

        return {
            "success": True,
            "image_id": image_id,
            "image_path": filename,
            "message": "Image added successfully"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/images/{image_id}")
async def delete_image(image_id: int):
    """Delete a product image."""
    success = db.delete_product_image(image_id)

    if not success:
        raise HTTPException(status_code=404, detail="Image not found")

    return {"success": True, "message": "Image deleted"}


@app.get("/api/history")
async def get_scan_history(limit: int = 50):
    """Get scan history."""
    history = db.get_scan_history(limit=limit)
    return {"history": history}


@app.post("/api/quick-add")
async def quick_add_product(
    name: str = Form(...),
    sku: str = Form(None),
    price: float = Form(None),
    category: str = Form(None),
    image: UploadFile = File(...)
):
    """
    Quick add a product with its first image in one request.
    Useful for rapid product registration.
    """
    try:
        # Create product
        product_id = db.add_product(
            name=name,
            sku=sku,
            price=price,
            category=category
        )

        # Process and save image
        image_data = await image.read()
        processed_image = preprocess_image(image_data)
        embedding = extract_embedding(processed_image)

        # Save image file
        file_extension = image.filename.split('.')[-1] if '.' in image.filename else 'jpg'
        filename = f"{product_id}_{uuid.uuid4().hex[:8]}.{file_extension}"
        image_path = IMAGES_DIR / filename
        processed_image.save(str(image_path), quality=90)

        # Save to database
        db.add_product_image(
            product_id=product_id,
            image_path=filename,
            embedding=embedding
        )

        return {
            "success": True,
            "product_id": product_id,
            "message": f"Product '{name}' added successfully"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "AI Product Scanner"}


# ==================== Run Server ====================

if __name__ == "__main__":
    import uvicorn
    from config import HOST, PORT, DEBUG

    print("=" * 50)
    print("🛒 AI Product Scanner")
    print("=" * 50)
    print(f"Starting server at http://{HOST}:{PORT}")
    print("Open in browser to access the scanner interface")
    print("=" * 50)

    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=DEBUG
    )
