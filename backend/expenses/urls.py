from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("transactions", views.TransactionViewSet)
router.register("categories", views.CategoryViewSet)
router.register("rules", views.RuleViewSet)

urlpatterns = [
    path("transactions/import/", views.import_view),
    path("transactions/recategorize/", views.recategorize_view),
    path("stats/monthly/", views.monthly_view),
    path("stats/categories/", views.categories_stats_view),
    path("stats/years/", views.years_view),
    path("", include(router.urls)),
]
