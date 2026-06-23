from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.future import select
from typing import List
from src.models import engine, Brand, Category, Product

app = FastAPI(title="Shop API", version="1.0.0")

# --- НАЧАЛО БЛОКА КЭШИРОВАНИЯ ---
# Это наш "сейф" в оперативной памяти. Пока сервер работает, данные тут.
brand_cache = {} 

def get_cached_brands():
    # Если в сейфе пусто, мы его наполняем (запрашиваем у БД)
    if not brand_cache:
        # Внимание: это упрощение. В реальном async коде тут нужен lock, 
        # но для учебного проекта и одного потока загрузки это ок.
        # Мы просто вернем пустой список, если БД еще не подключена, 
        # НО правильнее будет кэшировать внутри эндпоинта. Смотри ниже!
        pass
# --- КОНЕЦ БЛОКА КЭШИРОВАНИЯ ---

async_session_local = async_sessionmaker(bind=engine, expire_on_commit=False, future=True)

async def get_db():
    async with async_session_local() as session:
        yield session

# --- ИЗМЕНЕННЫЙ ЭНДПОИНТ С КЭШЕМ ---
@app.get("/brands/", response_model=List[dict])
async def get_all_brands(db: AsyncSession = Depends(get_db)):
    """Возвращает список всех уникальных брендов (с кэшированием)"""
    
    # 1. Проверяем, есть ли данные в кэше (в словаре)
    if brand_cache:
        print("✅ Данные взяты из кэша (база не тронута)!")
        return list(brand_cache.values())

    # 2. Если кэша нет — идем в базу
    print("💾 Запрос к базе данных...")
    result = await db.execute(select(Brand))
    brands = result.scalars().all()
    
    # 3. Сохраняем результат в кэш (в словарь)
    # Ключом будет ID, значением - данные бренда
    for b in brands:
        brand_cache[b.id] = {"id": b.id, "name": b.name}
    
    return list(brand_cache.values())

# --- Остальные эндпоинты (без изменений, они и так хорошие) ---

@app.get("/brand/{brand_name}", response_model=List[dict])
async def get_products_by_brand(brand_name: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Brand).where(Brand.name == brand_name))
    brand = result.scalars().first()
    if not brand:
        raise HTTPException(status_code=404, detail="Бренд не найден")
    
    products = brand.products
    return [
        {"id": p.id, "title": p.title, "price": p.price, "category": p.category.name if p.category else None} 
        for p in products
    ]

@app.get("/category/{category_name}", response_model=List[dict])
async def get_products_by_category(category_name: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Category).where(Category.name == category_name))
    category = result.scalars().first()
    if not category:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    
    products = category.products
    return [
        {"id": p.id, "title": p.title, "price": p.price, "brand": p.brand.name if p.brand else None}
        for p in products
    ]

@app.get("/products/", response_model=List[dict])
async def get_all_products(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product))
    products = result.scalars().all()
    return [
        {"id": p.id, "title": p.title, "price": p.price, "brand": p.brand.name, 
         "category": p.category.name, "rating": p.rating, "stock": p.stock}
        for p in products
    ]