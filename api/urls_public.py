from django.urls import path
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'status': 'ok'})


class ShopRegisterView(APIView):
    """নতুন দোকান রেজিস্ট্রেশন (single-tenant — একই SQLite DB)।"""

    permission_classes = [AllowAny]

    def post(self, request):
        from api.serializers.accounts import ShopSerializer
        from tenants.models import Shop

        data = request.data.copy()
        shop = Shop(
            member_id=data.get('member_id', ''),
            name=data.get('name', ''),
            proprietor=data.get('proprietor', ''),
            address=data.get('address', ''),
            phone=data.get('phone', ''),
            business_type_id=data.get('business_type'),
        )
        shop.save()
        return Response({'shop': ShopSerializer(shop).data}, status=201)


urlpatterns = [
    path('health/', HealthView.as_view(), name='health'),
    path('shops/register/', ShopRegisterView.as_view(), name='shop-register'),
]
