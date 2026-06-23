import asyncio
import aiohttp
from src.models import engine, async_session_maker, Brand, Category, Product, init_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

DUMMYJSON_URL = "https://dummyjson.com/products"

async def get_or_create_brand(session: AsyncSession, brand_name: str) -> Brand:
    result = await session.execute(select(Brand).where(Brand.name == brand_name))
    brand = result.scalars().first()
    if not brand:
        brand = Brand(name=brand_name)
        session.add(brand)
        await session.flush() # Получаем ID до коммита
    return brand

async def get_or_create_category(session: AsyncSession, cat_name: str) -> Category:
    result = await session.execute(select(Category).where(Category.name == cat_name))
    category = result.scalars().first()
    if not category:
        category = Category(name=cat_name)
        session.add(category)
        await session.flush()
    return category

async def load_data():
    await init_db()
    async with async_session_maker() as session:
        async with aiohttp.ClientSession() as http_session:
            async with http_session.get(DUMMYJSON_URL) as resp:
                data = await resp.json()
                products = data.get("products", [])
                loaded_count = 0
                
                for item in products:
                    # 1. Получаем или создаем Бренд
                    brand = await get_or_create_brand(session, item.get("brand", "Unknown"))
                    # 2. Получаем или создаем Категорию
                    category = await get_or_create_category(session, item.get("category", "Other"))
                    
                    # 3. Создаем Товар, привязывая по ID
                    product = Product(
                        title=item["title"],
                        price=float(item["price"]),
                        rating=item.get("rating"),
                        stock=item.get("stock"),
                        brand_id=brand.id,
                        category_id=category.id
                    )
                    session.add(product)
                    loaded_count += 1
                
                await session.commit()
                print(f"✅ Готово! Загружено товаров: {loaded_count}")

if __name__ == "__main__":
    asyncio.run(load_data())