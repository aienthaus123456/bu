# AI Product Scanner

An AI-powered product identification system for retail shops that uses image recognition instead of barcodes. Perfect for small retail stores that want a simple way to identify products at checkout without managing complex barcode systems.

## Features

- **AI-Powered Recognition**: Uses CLIP (Contrastive Language-Image Pre-training) model to identify products from images
- **Camera Integration**: Capture product images directly from your device's camera
- **Image Upload**: Upload existing product photos
- **Product Management**: Add, edit, and delete products with multiple training images
- **Quick Add**: Instantly add unrecognized products to the database
- **Scan History**: Track all product scans with confidence scores
- **REST API**: Full API for POS system integration
- **Responsive Design**: Works on desktop, tablet, and mobile devices

## Quick Start

### 1. Install Dependencies

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python main.py
```

Or with uvicorn directly:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Open in Browser

Navigate to `http://localhost:8000` in your web browser.

## Usage Guide

### Adding Products

1. Go to the **Products** page
2. Click **Add Product**
3. Fill in product details (name, SKU, price, category)
4. Upload one or more images of the product
   - Tip: Add images from different angles for better recognition
5. Click **Create Product**

### Scanning Products

1. Go to the **Scanner** page
2. Either:
   - Click **Use Camera** and capture a photo, or
   - Click **Upload Image** to select an existing photo
3. Click **Identify Product**
4. View matching results with confidence scores
5. Click **Select for POS** to use the product

### Quick Add (for unrecognized products)

When a product isn't recognized:
1. Click **Add This Product**
2. Fill in the product details
3. The scanned image is automatically used as the first training image

## API Integration

The app provides a REST API for integration with your existing POS system.

### Scan Endpoint

```bash
POST /api/scan
Content-Type: multipart/form-data

# Send image file in 'image' field
curl -X POST "http://localhost:8000/api/scan" \
  -F "image=@product_photo.jpg"
```

**Response:**
```json
{
  "success": true,
  "matches": [
    {
      "product_id": 1,
      "product_name": "Coca-Cola 500ml",
      "sku": "COK-500",
      "price": 1.99,
      "category": "Beverages",
      "confidence": 95.5
    }
  ],
  "message": "Found 1 matching product(s)"
}
```

### Product Management

```bash
# List all products
GET /api/products

# Search products
GET /api/products?search=cola

# Get single product
GET /api/products/{id}

# Create product
POST /api/products
{
  "name": "Product Name",
  "sku": "SKU-123",
  "price": 9.99,
  "category": "Category"
}

# Update product
PUT /api/products/{id}
{
  "name": "Updated Name",
  "price": 10.99
}

# Delete product
DELETE /api/products/{id}

# Add product image
POST /api/products/{id}/images
Content-Type: multipart/form-data
(image file)

# Quick add product with image
POST /api/quick-add
Content-Type: multipart/form-data
name=Product Name
sku=SKU-123
price=9.99
image=(file)
```

## Project Structure

```
ai-product-scanner/
├── main.py              # FastAPI application
├── config.py            # Configuration settings
├── database.py          # SQLite database operations
├── ai_service.py        # AI/ML model for image recognition
├── requirements.txt     # Python dependencies
├── templates/           # Jinja2 HTML templates
│   ├── base.html
│   ├── index.html       # Scanner page
│   ├── products.html    # Product management
│   └── history.html     # Scan history
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
└── data/                # Auto-created
    ├── products.db      # SQLite database
    └── images/          # Product images
```

## Configuration

Edit `config.py` to customize:

```python
# Matching sensitivity (0.0 - 1.0)
SIMILARITY_THRESHOLD = 0.75  # Higher = stricter matching

# Number of results to return
TOP_K_RESULTS = 5

# Server settings
HOST = "0.0.0.0"
PORT = 8000
```

## Tips for Best Results

1. **Multiple Training Images**: Add 3-5 images per product from different angles
2. **Consistent Lighting**: Take product photos in similar lighting conditions
3. **Clear Background**: Use a plain background when photographing products
4. **Similar Scanning Conditions**: Scan products in conditions similar to training images
5. **Unique Packaging**: Products with distinctive packaging work best

## System Requirements

- Python 3.8 or higher
- 4GB RAM minimum (8GB recommended for AI model)
- Modern web browser with camera access (for live scanning)

## Troubleshooting

### "No matching products found"
- Add more training images for the product
- Ensure the product is well-lit when scanning
- Check that similar products exist in the database

### AI Model Loading Slow
- First load downloads the CLIP model (~600MB)
- Subsequent loads are faster (model is cached)

### Camera Not Working
- Ensure browser has camera permissions
- Use HTTPS in production (required for camera access)
- Try the image upload option instead

## License

MIT License - Free for commercial and personal use.
