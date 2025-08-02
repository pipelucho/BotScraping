from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Product


class ProductListView(APIView):
    """API para listar productos"""
    
    def get(self, request):
        products = Product.objects.filter(is_available=True)[:50]
        data = []
        
        for product in products:
            data.append({
                'id': product.id,
                'title': product.title,
                'current_price': product.current_price,
                'original_price': product.original_price,
                'discount_percentage': product.discount_percentage,
                'rating': product.rating,
                'url': product.url,
                'image_url': product.image_url,
                'source': product.source,
                'scraped_at': product.scraped_at
            })
        
        return Response(data)


class ProductDetailView(APIView):
    """API para detalles de un producto"""
    
    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
            data = {
                'id': product.id,
                'title': product.title,
                'description': product.description,
                'current_price': product.current_price,
                'original_price': product.original_price,
                'discount_percentage': product.discount_percentage,
                'rating': product.rating,
                'url': product.url,
                'image_url': product.image_url,
                'source': product.source,
                'category': product.category,
                'scraped_at': product.scraped_at,
                'savings': product.savings
            }
            return Response(data)
        except Product.DoesNotExist:
            return Response({'error': 'Producto no encontrado'}, status=404)
