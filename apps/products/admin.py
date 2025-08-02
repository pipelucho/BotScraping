from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['title', 'source', 'current_price', 'discount_percentage', 'is_available', 'scraped_at']
    list_filter = ['source', 'is_available', 'scraped_at']
    search_fields = ['title', 'source']
    ordering = ['-scraped_at']
    readonly_fields = ['scraped_at', 'updated_at']
