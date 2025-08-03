"""
Script de prueba para el servicio de conversión de divisas
"""
import os
import sys
import django

# Configurar Django
sys.path.insert(0, os.path.abspath('.'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'scraping_project.settings')
django.setup()

from apps.products.currency_service import CurrencyService

def test_currency_service():
    """Probar el servicio de conversión de divisas"""
    print("=== PRUEBA DEL SERVICIO DE CONVERSIÓN DE DIVISAS ===\n")
    
    try:
        # Obtener TRM actual
        print("1. Obteniendo TRM actual...")
        trm_info = CurrencyService.get_trm_info()
        print(f"   TRM: ${trm_info['trm']:,.0f} COP/USD")
        print(f"   Fecha: {trm_info['formatted_date']}")
        print(f"   ¿Es valor por defecto?: {trm_info['is_default']}")
        print(f"   Última actualización: {trm_info['last_updated']}")
        print()
        
        # Probar conversiones
        print("2. Probando conversiones USD a COP...")
        test_amounts = [10.99, 25.50, 50.00, 100.00, 299.99]
        
        for usd_amount in test_amounts:
            cop_amount = CurrencyService.usd_to_cop(usd_amount)
            formatted_cop = CurrencyService.format_cop_price(cop_amount)
            print(f"   ${usd_amount:,.2f} USD = {formatted_cop}")
        
        print()
        print("3. Ejemplo con precios de productos...")
        
        # Simular precios de productos con margen
        profit_margin = 40  # 40%
        original_prices = [15.99, 29.99, 45.00, 89.99]
        
        for original_price in original_prices:
            # Precio con margen
            price_with_margin = original_price * (1 + profit_margin / 100)
            # Conversión a COP
            cop_price = CurrencyService.usd_to_cop(price_with_margin)
            formatted_cop = CurrencyService.format_cop_price(cop_price)
            
            print(f"   Precio original: ${original_price:,.2f} USD")
            print(f"   Con margen ({profit_margin}%): ${price_with_margin:,.2f} USD")
            print(f"   En COP: {formatted_cop}")
            print()
        
        print("✅ Todas las pruebas completadas exitosamente!")
        
    except Exception as e:
        print(f"❌ Error durante las pruebas: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_currency_service()
