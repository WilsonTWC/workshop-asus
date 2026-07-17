from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status

from app.models import Product, ProductPage
from app.repository import get_product, list_products

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=ProductPage)
def read_products(
    q: str | None = Query(None, description="Search query for product name or category"),
    sort: Literal["name", "price"] | None = Query(None, description="Sort by name or price"),
    order: Literal["asc", "desc"] = Query("asc", description="Sort order"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=20, description="Items per page"),
) -> ProductPage:
    products = list_products()
    
    # Search
    if q:
        q_lower = q.lower()
        products = [
            p for p in products
            if q_lower in p.name.lower() or q_lower in p.category.lower()
        ]
    
    # Calculate total before pagination
    total = len(products)
    
    # Sort
    if sort:
        if sort == "name":
            products.sort(key=lambda p: p.name, reverse=(order == "desc"))
        elif sort == "price":
            products.sort(key=lambda p: p.price, reverse=(order == "desc"))
    
    # Paginate
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    items = products[start_idx:end_idx]
    
    return ProductPage(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{product_id}", response_model=Product)
def read_product(product_id: int) -> Product:
    product = get_product(product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product
