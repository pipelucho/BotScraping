from django.core.management.base import BaseCommand
from apps.products.models import Product


class Command(BaseCommand):
    help = 'Actualiza los title_hash de productos existentes'

    def handle(self, *args, **options):
        self.stdout.write('Actualizando title_hash para productos existentes...')
        
        # Obtener productos sin hash o con hash temporal
        products_to_update = Product.objects.filter(
            title_hash__startswith='temp_hash'
        ) or Product.objects.filter(title_hash='')
        
        if not products_to_update.exists():
            # Si no hay productos con temp_hash, actualizar todos
            products_to_update = Product.objects.all()
        
        updated_count = 0
        for product in products_to_update:
            try:
                # Generar nuevo hash basado en el título
                new_hash = Product.generate_title_hash(product.title)
                
                # Verificar si ya existe un producto con este hash
                existing = Product.objects.filter(
                    title_hash=new_hash
                ).exclude(id=product.id).first()
                
                if existing:
                    self.stdout.write(
                        self.style.WARNING(
                            f'Producto duplicado encontrado: {product.title[:50]}...'
                        )
                    )
                    # Para duplicados, agregar timestamp al hash
                    import time
                    new_hash = f"{new_hash}_{int(time.time())}_{product.id}"
                    new_hash = new_hash[:64]  # Limitar a 64 caracteres
                
                product.title_hash = new_hash
                product.save(update_fields=['title_hash'])
                updated_count += 1
                
                if updated_count % 100 == 0:
                    self.stdout.write(f'Actualizados {updated_count} productos...')
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'Error actualizando producto {product.id}: {e}'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully updated {updated_count} productos'
            )
        )
