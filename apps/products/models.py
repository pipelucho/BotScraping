from django.db import models
import hashlib


class Product(models.Model):
    """Modelo para almacenar productos encontrados por scraping"""
    
    title = models.CharField(max_length=500)
    title_hash = models.CharField(
        max_length=64, unique=True, db_index=True
    )  # Hash único del título
    description = models.TextField(blank=True)
    current_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True
    )
    original_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True
    )
    discount_percentage = models.IntegerField(default=0)
    rating = models.FloatField(null=True, blank=True)
    url = models.URLField(max_length=1000)
    image_url = models.URLField(max_length=1000, blank=True)
    source = models.CharField(max_length=100)  # Amazon, AliExpress, etc.
    category = models.CharField(max_length=200, blank=True)
    is_available = models.BooleanField(default=True)
    
    # Metadatos
    scraped_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    scraping_task = models.ForeignKey(
        'scraping_manager.ScrapingTask',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    
    class Meta:
        ordering = ['-scraped_at']
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        indexes = [
            models.Index(fields=['source', 'is_available']),
            models.Index(fields=['discount_percentage']),
            models.Index(fields=['scraped_at']),
            models.Index(fields=['title_hash']),
        ]
    
    def save(self, *args, **kwargs):
        """Generar hash del título antes de guardar"""
        if not self.title_hash:
            self.title_hash = self.generate_title_hash(self.title)
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_title_hash(title):
        """Genera un hash único basado en el título limpio"""
        # Limpiar el título para normalización
        clean_title = title.strip().lower()
        # Remover caracteres especiales y espacios extra
        clean_title = ' '.join(clean_title.split())
        # Generar hash SHA-256
        return hashlib.sha256(clean_title.encode('utf-8')).hexdigest()
    
    @classmethod
    def get_or_create_product(cls, title, url, source, **defaults):
        """
        Obtiene un producto existente o crea uno nuevo basado en el título.
        Evita duplicados usando el hash del título.
        """
        title_hash = cls.generate_title_hash(title)
        
        try:
            # Buscar producto existente por hash del título
            product = cls.objects.get(title_hash=title_hash)
            return product, False  # False = no fue creado
        except cls.DoesNotExist:
            # Crear nuevo producto
            defaults.update({
                'title': title,
                'title_hash': title_hash,
                'url': url,
                'source': source,
            })
            product = cls.objects.create(**defaults)
            return product, True  # True = fue creado
    
    def __str__(self):
        return f"{self.title[:50]} - {self.source}"
    
    @property
    def savings(self):
        """Calcula el ahorro en precio"""
        if self.original_price and self.current_price:
            return self.original_price - self.current_price
        return 0


class PriceHistory(models.Model):
    """Historial de precios para seguimiento temporal"""
    
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='price_history'
    )
    current_price = models.DecimalField(max_digits=10, decimal_places=2)
    original_price = models.DecimalField(
        max_digits=10, decimal_places=2, null=True
    )
    discount_percentage = models.IntegerField(default=0)
    rating = models.FloatField(null=True, blank=True)
    is_available = models.BooleanField(default=True)
    recorded_at = models.DateTimeField(auto_now_add=True)
    
    # Clasificación basada en la búsqueda que encontró este producto
    search_classification = models.CharField(
        max_length=200,
        default='sin_clasificar',
        help_text="Palabra clave de búsqueda que encontró este producto"
    )
    
    # Información adicional del momento de captura
    scraping_task = models.ForeignKey(
        'scraping_manager.ScrapingTask',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    class Meta:
        ordering = ['-recorded_at']
        verbose_name = 'Historial de Precio'
        verbose_name_plural = 'Historial de Precios'
        indexes = [
            models.Index(fields=['product', 'recorded_at']),
            models.Index(fields=['recorded_at']),
            models.Index(fields=['search_classification']),
            models.Index(fields=['product', 'search_classification']),
        ]
    
    def __str__(self):
        date_str = self.recorded_at.strftime('%Y-%m-%d %H:%M')
        return (
            f"{self.product.title[:30]} - "
            f"${self.current_price} - {self.search_classification} "
            f"({date_str})"
        )
    
    @property
    def savings(self):
        """Calcula el ahorro en este momento"""
        if self.original_price and self.current_price:
            return self.original_price - self.current_price
        return 0
