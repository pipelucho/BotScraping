#!/usr/bin/env python
"""
Script para resetear completamente la base de datos del proyecto de scraping
"""
import os
import sys
import django

# Configurar Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'scraping_project.settings')
django.setup()

from apps.products.models import Product, PriceHistory
from apps.scraping_manager.models import ScrapingTask

def reset_database():
    """Elimina todos los datos de la base de datos"""
    
    print("🗑️  Iniciando limpieza de la base de datos...")
    
    # Mostrar estadísticas actuales
    products_count = Product.objects.count()
    price_history_count = PriceHistory.objects.count()
    tasks_count = ScrapingTask.objects.count()
    
    print(f"📊 Datos actuales:")
    print(f"   - Productos: {products_count}")
    print(f"   - Historial de precios: {price_history_count}")
    print(f"   - Tareas de scraping: {tasks_count}")
    
    if products_count == 0 and price_history_count == 0 and tasks_count == 0:
        print("✅ La base de datos ya está vacía.")
        return
    
    # Confirmar la acción
    confirm = input("\n⚠️  ¿Estás seguro de que quieres eliminar TODOS los datos? (escribe 'SI' para confirmar): ")
    
    if confirm.upper() != 'SI':
        print("❌ Operación cancelada.")
        return
    
    try:
        # Eliminar en orden correcto para evitar problemas de foreign keys
        print("\n🧹 Eliminando datos...")
        
        # 1. Eliminar historial de precios (tiene FK a Product y ScrapingTask)
        deleted_price_history = PriceHistory.objects.all().delete()
        print(f"   ✅ Historial de precios eliminado: {deleted_price_history[0]} registros")
        
        # 2. Eliminar productos
        deleted_products = Product.objects.all().delete()
        print(f"   ✅ Productos eliminados: {deleted_products[0]} registros")
        
        # 3. Eliminar tareas de scraping
        deleted_tasks = ScrapingTask.objects.all().delete()
        print(f"   ✅ Tareas de scraping eliminadas: {deleted_tasks[0]} registros")
        
        print("\n🎉 ¡Base de datos limpiada exitosamente!")
        print("📝 Ahora puedes ejecutar scraping desde cero.")
        
        # Verificar que todo está limpio
        print(f"\n🔍 Verificación final:")
        print(f"   - Productos: {Product.objects.count()}")
        print(f"   - Historial de precios: {PriceHistory.objects.count()}")
        print(f"   - Tareas de scraping: {ScrapingTask.objects.count()}")
        
    except Exception as e:
        print(f"❌ Error al limpiar la base de datos: {e}")
        return False
    
    return True

if __name__ == "__main__":
    reset_database()
