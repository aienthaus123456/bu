"""Database operations for the AI Product Scanner."""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional
import numpy as np

from config import DATABASE_PATH


def get_connection():
    """Get database connection."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """Initialize the database with required tables."""
    conn = get_connection()
    cursor = conn.cursor()

    # Products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            sku TEXT UNIQUE,
            price REAL,
            category TEXT,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Product images table (stores embeddings)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS product_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            image_path TEXT NOT NULL,
            embedding TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
        )
    """)

    # Scan history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scan_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            confidence REAL,
            image_path TEXT,
            scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialized successfully!")


def add_product(name: str, sku: str = None, price: float = None,
                category: str = None, description: str = None) -> int:
    """Add a new product to the database."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO products (name, sku, price, category, description)
        VALUES (?, ?, ?, ?, ?)
    """, (name, sku, price, category, description))

    product_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return product_id


def update_product(product_id: int, **kwargs) -> bool:
    """Update product details."""
    allowed_fields = {'name', 'sku', 'price', 'category', 'description'}
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}

    if not updates:
        return False

    updates['updated_at'] = datetime.now().isoformat()

    set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
    values = list(updates.values()) + [product_id]

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"UPDATE products SET {set_clause} WHERE id = ?", values)
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def delete_product(product_id: int) -> bool:
    """Delete a product and its images."""
    conn = get_connection()
    cursor = conn.cursor()

    # Delete associated images
    cursor.execute("DELETE FROM product_images WHERE product_id = ?", (product_id,))
    # Delete product
    cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))

    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def get_product(product_id: int) -> Optional[dict]:
    """Get a product by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)
    return None


def get_all_products() -> list:
    """Get all products."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def search_products(query: str) -> list:
    """Search products by name, SKU, or category."""
    conn = get_connection()
    cursor = conn.cursor()
    search_term = f"%{query}%"
    cursor.execute("""
        SELECT * FROM products
        WHERE name LIKE ? OR sku LIKE ? OR category LIKE ?
        ORDER BY name
    """, (search_term, search_term, search_term))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def add_product_image(product_id: int, image_path: str, embedding: np.ndarray) -> int:
    """Add a product image with its embedding."""
    conn = get_connection()
    cursor = conn.cursor()

    # Convert embedding to JSON string
    embedding_json = json.dumps(embedding.tolist())

    cursor.execute("""
        INSERT INTO product_images (product_id, image_path, embedding)
        VALUES (?, ?, ?)
    """, (product_id, image_path, embedding_json))

    image_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return image_id


def get_all_embeddings() -> list:
    """Get all product images with embeddings for matching."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT pi.id, pi.product_id, pi.image_path, pi.embedding,
               p.name, p.sku, p.price, p.category
        FROM product_images pi
        JOIN products p ON pi.product_id = p.id
    """)
    rows = cursor.fetchall()
    conn.close()

    results = []
    for row in rows:
        row_dict = dict(row)
        row_dict['embedding'] = np.array(json.loads(row_dict['embedding']))
        results.append(row_dict)

    return results


def get_product_images(product_id: int) -> list:
    """Get all images for a product."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, image_path, created_at
        FROM product_images
        WHERE product_id = ?
    """, (product_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def delete_product_image(image_id: int) -> bool:
    """Delete a product image."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM product_images WHERE id = ?", (image_id,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def add_scan_history(product_id: int, confidence: float, image_path: str = None) -> int:
    """Add a scan to history."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO scan_history (product_id, confidence, image_path)
        VALUES (?, ?, ?)
    """, (product_id, confidence, image_path))
    scan_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return scan_id


def get_scan_history(limit: int = 50) -> list:
    """Get recent scan history."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT sh.*, p.name as product_name, p.price
        FROM scan_history sh
        LEFT JOIN products p ON sh.product_id = p.id
        ORDER BY sh.scanned_at DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# Initialize database on import
init_database()
