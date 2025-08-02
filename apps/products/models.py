from django.db import models


class Product(models.Model):
    """Modelo para almacenar productos encontrados por scraping"""
    
    title = models.CharField(max_length=500)
    description = models.TextField(blank=True)
    current_price = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True)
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
        ]
    
    def __str__(self):
        return f"{self.title[:50]} - {self.source}"
    
    @property
    def savings(self):
        """Calcula el ahorro en precio"""
        if self.original_price and self.current_price:
            return self.original_price - self.current_price
        return 0
